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

    # station capacity overrun raises (D-07)
    with pytest.raises(tm.TemplateMapError) as ei:
        tm.select_template(root, "K95", "Km30+087", "Km30+800", station_count=11)
    assert "capacity_rows" in str(ei.value)

    # lift capacity is a property of lift-bearing maps only (review W5): a map
    # that declares lift_input cells still raises on over-capacity (D-07)...
    lift_bearing = {
        **_load(K95_FP),
        "writable_inputs": _load(K95_FP)["writable_inputs"]
        + [{"sheet": "KL", "ref": "I4", "role": "lift_input"}],
        "capacity_lifts": 2,
    }
    with pytest.raises(tm.TemplateMapError) as ei:
        tm.select_template(
            root, "K95", "Km30+087", "Km30+800", lift_count=7, expected=lift_bearing
        )
    assert "capacity_lifts" in str(ei.value)
    # ...while a station-grain map (committed fixture, no lift_input cells)
    # never demands lift capacity, so the same lift_count selects fine.
    assert (
        tm.select_template(root, "K95", "Km30+087", "Km30+800", lift_count=7)
        == exact
    )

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


def _build_synthetic_workbook(tmp_path, filename="synthetic_k95.xlsx"):
    """A synthetic-but-valid K95-shaped workbook for the live fingerprint
    regression (gap 1, DOC-01). Saved as .xlsx so package_parts are all zero
    and has_vba is False; the print set, print areas, writable cells (one left
    empty), derived formula cells, and the lytrinh1 defined name mirror the
    committed K95 fixture shape."""
    from openpyxl import Workbook
    from openpyxl.workbook.defined_name import DefinedName

    wb = Workbook()
    wb.remove(wb.active)

    code = wb.create_sheet("code in")
    code["A1"] = (
        "Sub lnloc()\nSheets(\"BIA1\").PrintOut\nSheets(\"DM\").PrintOut\n"
        "Sheets(\"PYC\").PrintOut\nSheets(\"NT\").PrintOut\n"
        "Sheets(\"KT\").PrintOut\nSheets(\"KL\").PrintOut\nEnd Sub"
    )

    for name in ("BIA1", "DM", "PYC", "NT", "KT", "KL"):
        ws = wb.create_sheet(name)
        ws.print_area = "A1:E9"

    ly = wb.create_sheet("Lýtrinh")
    ly["N4"] = "Km30+087"
    ly["N5"] = None  # empty in-band station cell must stay a valid writable input
    ly["L4"] = "1"
    ly["L5"] = "2"
    ly["L6"] = "3"

    data = wb.create_sheet("DATA")
    data["B2"] = "KCS"
    data["B3"] = "Km30+087"
    ml = wb.create_sheet("Muc luc")
    ml["D2"] = "Km30+087"
    ihs = wb.create_sheet("In HS")
    ihs["B2"] = "Km30+087"
    # PYC and KL already exist as print-set sheets; set their cells in place
    wb["PYC"]["O3"] = "KCS"
    wb["KL"]["F13"] = "=SUM(A1:A2)"
    wb["KL"]["E14"] = "=B1-B2"
    wb["KL"]["I14"] = "=C1*C2"
    dt = wb.create_sheet("dtich")
    dt["G60"] = "=SUM(D1:D2)"
    dt["G77"] = "=SUM(E1:E2)"

    wb.defined_names.add(DefinedName("lytrinh1", attr_text="Lýtrinh!$N$4"))

    # a "Dap nen K95" parent folder so classify_template resolves the class
    folder = tmp_path / "02 Dap nen K95"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename
    wb.save(path)
    return path


def _synthetic_expected():
    """Clean synthetic expected dict matching _build_synthetic_workbook. The
    out-of-bounds ref (Lýtrinh!N99) is deliberately NOT here so the clean
    validate_fingerprint == [] assertion holds; it is exercised separately."""
    sheets = [
        "code in", "BIA1", "DM", "PYC", "NT", "KT", "KL",
        "Lýtrinh", "DATA", "Muc luc", "In HS", "dtich",
    ]
    return {
        "k_class": "K95",
        "sheet_count": len(sheets),
        "sheets": sheets,
        "print_set": ["BIA1", "DM", "PYC", "NT", "KT", "KL"],
        "print_areas": {n: "A1:E9" for n in ("BIA1", "DM", "PYC", "NT", "KT", "KL")},
        "has_vba": False,
        "package_parts": {"ctrlProps": 0, "ole": 0, "externalLinks": 0, "printerSettings": 0},
        "identity": {},
        "station_table": "Lýtrinh L4:P191",
        "required_sheets": sheets,
        "writable_inputs": [
            {"sheet": "DATA", "ref": "B2", "role": "identity"},
            {"sheet": "DATA", "ref": "B3", "role": "identity"},
            {"sheet": "Muc luc", "ref": "D2", "role": "identity"},
            {"sheet": "In HS", "ref": "B2", "role": "identity"},
            {"sheet": "PYC", "ref": "O3", "role": "identity"},
            {"sheet": "Lýtrinh", "ref": "N4", "role": "station_input"},
            {"sheet": "Lýtrinh", "ref": "N5", "role": "station_input"},
        ],
        "derived_formulas": {
            "per_station_area": [{"sheet": "KL", "ref": "F13"}],
            "interval_length": [{"sheet": "KL", "ref": "E14"}],
            "interval_volume": [{"sheet": "KL", "ref": "I14"}, {"sheet": "dtich", "ref": "G60"}],
            "printed_total": [{"sheet": "dtich", "ref": "G77"}],
        },
        "defined_names": ["lytrinh1"],
        "capacity_rows": 2,
        "capacity_lifts": 0,
    }


def test_fingerprint_live_regression(tmp_path, monkeypatch):
    """Gap 1 (DOC-01): fingerprint() sees live cells through a row/column bounds
    test, not the always-False Worksheet membership gate. No monkeypatch of
    fingerprint or validate_fingerprint. The synthetic workbook proves the
    writable and derived sets; the real golden K95 arm skips when the templates
    tree is absent."""
    import openpyxl

    import kcs_core.template_map as tm

    path = _build_synthetic_workbook(tmp_path)
    expected = _synthetic_expected()

    # fingerprint loads the workbook exactly once (print-set read reuses it)
    calls: list = []
    orig_load = openpyxl.load_workbook

    def counting_load(*a, **k):
        calls.append(a)
        return orig_load(*a, **k)

    monkeypatch.setattr(openpyxl, "load_workbook", counting_load)

    # the synthetic map drives fingerprint (load_cell_map is the map source,
    # not the live inspection path — fingerprint/validate_fingerprint are real)
    with monkeypatch.context() as m:
        m.setattr(tm, "load_cell_map", lambda k: expected)
        fp = tm.fingerprint(path)
        assert len(calls) == 1

        # every in-bounds non-formula mapped cell is live, incl. the EMPTY N5
        live_w = {(wi["sheet"], wi["ref"]) for wi in fp.writable_inputs}
        for wi in expected["writable_inputs"]:
            assert (wi["sheet"], wi["ref"]) in live_w
        assert ("Lýtrinh", "N5") in live_w

        # every mapped formula cell is live in the right role
        for role, cells in expected["derived_formulas"].items():
            live = {(c["sheet"], c["ref"]) for c in fp.derived_formulas[role]}
            for cell in cells:
                assert (cell["sheet"], cell["ref"]) in live

        # clean fingerprint validates with no errors
        assert tm.validate_fingerprint(fp, expected) == []

        # an out-of-bounds mapped ref is dropped from the live set and reported
        # as a missing writable input (fail-closed direction kept)
        oob_expected = {
            **expected,
            "writable_inputs": expected["writable_inputs"]
            + [{"sheet": "Lýtrinh", "ref": "N99", "role": "station_input"}],
        }
        assert ("Lýtrinh", "N99") not in live_w
        oob_errors = tm.validate_fingerprint(fp, oob_expected)
        assert any("Lýtrinh!N99" in e for e in oob_errors)

    # real-samples arm: golden K95 and K98 (skips when the templates tree is
    # absent). The committed maps must validate clean in FULL against the live
    # golden templates (gap 2, DOC-01) — capacity now included. The writable
    # count is derived dynamically from the committed map, not hard-coded
    # (cross-plan data contract, 05-06 checker note).
    repo_root = Path(__file__).resolve().parents[1]
    templates_root = repo_root / "templates"
    if not templates_root.is_dir():
        pytest.skip("no real templates tree")
    golden = next(
        templates_root.rglob("04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm"),
        None,
    )
    if golden is None:
        pytest.skip("no golden K95 sample")
    real_fp = tm.fingerprint(golden)
    assert len(real_fp.writable_inputs) == len(_load(K95_FP)["writable_inputs"])
    for role in ("per_station_area", "interval_length", "interval_volume", "printed_total"):
        assert real_fp.derived_formulas[role]
    assert tm.validate_fingerprint(real_fp, _load(K95_FP)) == []

    golden98 = next(
        templates_root.rglob("04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm"),
        None,
    )
    if golden98 is None:
        pytest.skip("no golden K98 sample")
    real_fp98 = tm.fingerprint(golden98)
    assert len(real_fp98.writable_inputs) == len(_load(K98_FP)["writable_inputs"])
    assert tm.validate_fingerprint(real_fp98, _load(K98_FP)) == []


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


def test_manifest(tmp_path, monkeypatch):
    """D-10/D-11/D-12/DOC-02: build_manifest order is the template macro print
    set (BIA1 then DM then PYC then NT then KT then KL); each entry carries
    print_area, page_count, paper, orientation; warnings is empty on a clean
    layout. manifest_token binds the approval to that content (reviewer human);
    token_valid True for the exact manifest, False once the order is shuffled.
    An empty print_set_from_macro result raises DossierError (DOC-02 empty)."""
    import kcs_core.dossier as d

    from kcs_core.profile import token_valid
    from kcs_core.run import start_run

    order = _load(PRINT_SET)["order"]
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    staged = tmp_path / "staged.xlsm"
    staged.write_bytes(b"PK staged")
    template = tmp_path / "t.xlsm"
    template.write_bytes(b"PK template")

    monkeypatch.setattr(d.template_map, "print_set_from_macro", lambda t: order)
    layout = [
        {
            "name": n,
            "print_area": "A1:E9",
            "page_count": 1,
            "paper": 9,
            "orientation": 1,
            "blank": False,
        }
        for n in order
    ]
    monkeypatch.setattr(d.office, "inspect_print_layout", lambda staged, sheets: layout)

    manifest = d.build_manifest(run_dir, staged, template)
    assert manifest["order"] == order
    assert [s["name"] for s in manifest["sheets"]] == order
    assert manifest["warnings"] == []
    for s in manifest["sheets"]:
        assert s["print_area"] and s["page_count"] == 1
        assert "paper" in s and "orientation" in s
    pm = _load(run_dir / "dossier" / "print_manifest.json")
    assert pm["order"] == order

    tok = d.manifest_token(manifest, reviewer="human")
    assert tok["gate"] == "print_manifest" and tok["approved"] is True
    assert token_valid(tok, manifest) is True
    shuffled = dict(manifest)
    shuffled["order"] = list(reversed(order))
    assert token_valid(tok, shuffled) is False

    d.write_dossier_approvals(run_dir, tok)
    ledger = _load(run_dir / "dossier_approvals.json")
    assert any(t["gate"] == "print_manifest" for t in ledger)

    # empty print set blocks the manifest (DOC-02 empty)
    monkeypatch.setattr(d.template_map, "print_set_from_macro", lambda t: [])
    with pytest.raises(d.DossierError) as ei:
        d.build_manifest(run_dir, staged, template)
    assert "empty print set" in str(ei.value)


def test_manifest_blank(tmp_path, monkeypatch):
    """D-12: a listed sheet that is blank blocks export with that sheet named,
    and is retained (not omitted) in the inspectable print_manifest.json."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    order = _load(PRINT_SET)["order"]
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    staged = tmp_path / "staged.xlsm"
    staged.write_bytes(b"PK staged")
    template = tmp_path / "t.xlsm"
    template.write_bytes(b"PK template")

    monkeypatch.setattr(d.template_map, "print_set_from_macro", lambda t: order)
    layout = [
        {
            "name": n,
            "print_area": "A1:E9",
            "page_count": 1,
            "paper": 9,
            "orientation": 1,
            "blank": False,
        }
        for n in order
    ]
    layout[2]["blank"] = True  # PYC renders blank
    monkeypatch.setattr(d.office, "inspect_print_layout", lambda staged, sheets: layout)

    with pytest.raises(d.DossierError) as ei:
        d.build_manifest(run_dir, staged, template)
    assert "PYC" in str(ei.value)
    # the manifest is still written (inspectable) and keeps the problematic sheet
    pm = _load(run_dir / "dossier" / "print_manifest.json")
    assert [s["name"] for s in pm["sheets"]] == order
    assert pm["warnings"]


def test_pdf_gates(tmp_path, monkeypatch):
    """D-05/D-09/D-11/D-12/D-13: export_dossier_pdf is gated on a valid
    content-bound print_manifest approval and a clean cell_diff; promote_pair
    requires a current pdf approval and byte-copies both staged files to a
    unique template-style stem under run_dir/dossier/, never overwriting (a
    second promote uses a -2 suffix). Source template stays byte-identical."""
    import hashlib

    import kcs_core.dossier as d
    import kcs_core.office as office

    from kcs_core.run import start_run

    order = _load(PRINT_SET)["order"]
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok"), ("Km30+200", "200.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0), (100.0, 40.0)])
    real_assert_dossier_writable = d.assert_dossier_writable
    monkeypatch.setattr(d, "assert_dossier_writable", lambda *a, **k: None)

    staging_dir = run_dir / "dossier" / "staging"
    staging_dir.mkdir(parents=True, exist_ok=True)
    staged = staging_dir / "DIAGNOSTIC-1.xlsm"
    staged.write_bytes(b"PK staged xlsm")
    template = tmp_path / "04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm"
    template.write_bytes(b"PK template")

    def fake_export(s, pdf, print_sheets=None):
        Path(pdf).write_bytes(b"%PDF-1.4 fake binary /Type /Page body")
        return None

    monkeypatch.setattr(office, "export_pdf", fake_export)
    monkeypatch.setattr(d, "_pdf_page_count", lambda path: 6)

    layout = [
        {"name": n, "print_area": "A1:E9", "page_count": 1, "paper": 9,
         "orientation": 1, "blank": False}
        for n in order
    ]
    monkeypatch.setattr(d.template_map, "print_set_from_macro", lambda t: order)
    monkeypatch.setattr(d.office, "inspect_print_layout", lambda staged, sheets: layout)
    manifest = d.build_manifest(run_dir, staged, template)
    assert manifest["warnings"] == []

    # a clean cell_diff.json must exist before the export gates are reachable
    # (gap 6: a missing diff refuses, so seed one to exercise the later gates)
    (run_dir / "dossier" / "cell_diff.json").write_text(
        json.dumps({"first": None, "count": 0, "diffs": []}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # GATE: no print_manifest approval token yet refuses export (D-11)
    with pytest.raises(d.DossierError) as ei:
        d.export_dossier_pdf(run_dir, "rid-1", staged)
    assert "print_manifest" in str(ei.value)

    d.write_dossier_approvals(run_dir, d.manifest_token(manifest))

    # GATE: manifest content changed after approval invalidates the token (D-11)
    pm = _load(run_dir / "dossier" / "print_manifest.json")
    pm["order"] = list(reversed(pm["order"]))
    (run_dir / "dossier" / "print_manifest.json").write_text(
        json.dumps(pm, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with pytest.raises(d.DossierError):
        d.export_dossier_pdf(run_dir, "rid-1", staged)
    (run_dir / "dossier" / "print_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # GATE: cell_diff.json with remaining diffs refuses (D-05)
    (run_dir / "dossier" / "cell_diff.json").write_text(
        json.dumps(
            {"first": {"ref": "F13"}, "count": 1,
             "diffs": [{"sheet": "KL", "ref": "F13", "core": "2.00", "excel": "9.00"}]},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    with pytest.raises(d.DossierError) as ei:
        d.export_dossier_pdf(run_dir, "rid-1", staged)
    assert "cell diff" in str(ei.value)
    (run_dir / "dossier" / "cell_diff.json").write_text(
        json.dumps({"first": None, "count": 0, "diffs": []}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # clean export -> staged .pdf + compact print_preview.json carrying the
    # staged XLSM sha (gap 8: promotion re-verifies against it)
    pdf = d.export_dossier_pdf(run_dir, "rid-1", staged)
    assert pdf.suffix == ".pdf"
    assert pdf.is_relative_to(run_dir / "dossier" / "staging")
    preview = _load(run_dir / "dossier" / "print_preview.json")
    assert preview["page_count"] == 6 and preview["order"] == order
    assert preview["staged_xlsm_sha256"] == hashlib.sha256(staged.read_bytes()).hexdigest()

    # pdf approval then promote_pair -> unique template-style stem (D-09/D-13)
    meta = dict(preview)
    meta["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
    d.write_dossier_approvals(run_dir, d.pdf_token(meta, reviewer="human"))

    # tamper: a staged XLSM changed after export refuses promotion (gap 8)
    orig_staged = staged.read_bytes()
    staged.write_bytes(orig_staged[:-1] + b"\x00")
    with pytest.raises(d.DossierError) as ei:
        d.promote_pair(run_dir, "rid-1", staged, pdf, template, "Km30+087", "Km30+800")
    assert "sha256" in str(ei.value)
    staged.write_bytes(orig_staged)

    xlsm_out, pdf_out = d.promote_pair(
        run_dir, "rid-1", staged, pdf, template, "Km30+087", "Km30+800"
    )
    assert xlsm_out.exists() and pdf_out.exists()
    assert xlsm_out.is_relative_to(run_dir / "dossier")
    assert not xlsm_out.is_relative_to(run_dir / "dossier" / "staging")
    assert "Km30+087-Km30+800" in xlsm_out.name
    assert xlsm_out.stem == pdf_out.stem
    assert template.read_bytes() == b"PK template"  # source untouched
    # gap 8 acceptance: the promoted pair is byte-identical to the staged pair
    assert hashlib.sha256(xlsm_out.read_bytes()).hexdigest() == hashlib.sha256(staged.read_bytes()).hexdigest()
    assert hashlib.sha256(pdf_out.read_bytes()).hexdigest() == hashlib.sha256(pdf.read_bytes()).hexdigest()

    # promote again: same stem, -2 suffix, never overwrites (D-09)
    xlsm2, pdf2 = d.promote_pair(run_dir, "rid-1", staged, pdf, template, "Km30+087", "Km30+800")
    assert xlsm2.name == f"{xlsm_out.stem}-2.xlsm"
    assert pdf2.name == f"{pdf_out.stem}-2.pdf"

    # locked-run: promotion refuses via the write gate (gap 8, review W4)
    locked = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    locked_manifest = _load(locked / "run.json")
    locked_manifest["status"] = "locked"
    (locked / "run.json").write_text(
        json.dumps(locked_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    locked_staging = locked / "dossier" / "staging"
    locked_staging.mkdir(parents=True, exist_ok=True)
    locked_xlsm = locked_staging / "DIAGNOSTIC-1.xlsm"
    locked_xlsm.write_bytes(b"PK locked xlsm")
    locked_pdf = locked_staging / "DIAGNOSTIC-1.pdf"
    locked_pdf.write_bytes(b"%PDF locked")
    locked_preview = {
        "page_count": 1,
        "order": order,
        "staged_xlsm_sha256": hashlib.sha256(locked_xlsm.read_bytes()).hexdigest(),
    }
    (locked / "dossier" / "print_preview.json").write_text(
        json.dumps(locked_preview, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    locked_meta = dict(locked_preview)
    locked_meta["pdf_sha256"] = hashlib.sha256(locked_pdf.read_bytes()).hexdigest()
    d.write_dossier_approvals(locked, d.pdf_token(locked_meta, reviewer="human"))
    with monkeypatch.context() as m:
        m.setattr(d, "assert_dossier_writable", real_assert_dossier_writable)
        with pytest.raises(d.DossierError) as ei:
            d.promote_pair(
                locked, "rid-1", locked_xlsm, locked_pdf, template, "Km30+087", "Km30+800"
            )
        assert "locked" in str(ei.value)


def test_com_error_wrapped(tmp_path, monkeypatch):
    """Gap 7 (review W2): a pywintypes.com_error from Excel COM surfaces as one
    named RuntimeError from each of the three office entry points — never the
    raw com_error type escaping to the CLI's except arms."""
    import pywintypes
    import win32com.client

    import kcs_core.office as office

    template = tmp_path / "t.xlsm"
    template.write_bytes(b"PK template")
    staging = tmp_path / "s.xlsm"

    def boom(*a, **k):
        raise pywintypes.com_error(-2147467259, "test", None, None)

    monkeypatch.setattr(win32com.client, "DispatchEx", boom)

    with pytest.raises(RuntimeError) as ei:
        office.fill_and_recalc(template, staging)
    assert "fill_and_recalc" in str(ei.value)

    with pytest.raises(RuntimeError) as ei:
        office.inspect_print_layout(staging, ["BIA1"])
    assert "inspect_print_layout" in str(ei.value)

    with pytest.raises(RuntimeError) as ei:
        office.export_pdf(staging, tmp_path / "o.pdf", ["BIA1"])
    assert "export_pdf" in str(ei.value)


def test_pdf_export_requires_cell_diff(tmp_path, monkeypatch):
    """Gap 6: export_dossier_pdf on a run whose dossier/cell_diff.json is absent
    raises DossierError naming cell_diff.json and the --fill step — a missing
    diff is never read as a clean diff."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    monkeypatch.setattr(d, "assert_dossier_writable", lambda *a, **k: None)
    staged = tmp_path / "staged.xlsm"
    staged.write_bytes(b"PK staged")

    with pytest.raises(d.DossierError) as ei:
        d.export_dossier_pdf(run_dir, "rid-1", staged)
    message = str(ei.value)
    assert "cell_diff.json" in message
    assert "--fill" in message


def test_null_cell_diff_refuses(tmp_path, monkeypatch):
    """WR-02: a dossier/cell_diff.json holding JSON null makes
    export_dossier_pdf raise DossierError naming cell_diff.json (never
    AttributeError), before any .get or COM call."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    monkeypatch.setattr(d, "assert_dossier_writable", lambda *a, **k: None)
    staged = tmp_path / "staged.xlsm"
    staged.write_bytes(b"PK staged")
    (run_dir / "dossier").mkdir(parents=True, exist_ok=True)
    (run_dir / "dossier" / "cell_diff.json").write_text("null", encoding="utf-8")

    with pytest.raises(d.DossierError) as ei:
        d.export_dossier_pdf(run_dir, "rid-1", staged)
    message = str(ei.value)
    assert "cell_diff.json" in message
    assert "--fill" in message


def test_pdf_export_requires_order(tmp_path, monkeypatch):
    """DOC-02 ordering edge: a manifest missing the order key, or carrying an
    empty order list, refuses with a DossierError naming the manifest — never a
    KeyError and never an arbitrary-sequence export."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    monkeypatch.setattr(d, "assert_dossier_writable", lambda *a, **k: None)
    staged = tmp_path / "staged.xlsm"
    staged.write_bytes(b"PK staged")
    (run_dir / "dossier").mkdir(parents=True, exist_ok=True)
    (run_dir / "dossier" / "cell_diff.json").write_text(
        json.dumps({"first": None, "count": 0, "diffs": []}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for manifest in ({"sheets": []}, {"order": [], "sheets": []}):
        (run_dir / "dossier" / "print_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        d.write_dossier_approvals(run_dir, d.manifest_token(manifest))
        with pytest.raises(d.DossierError) as ei:
            d.export_dossier_pdf(run_dir, "rid-1", staged)
        assert "print_manifest.json" in str(ei.value)


def test_pdf_page_count_spellings(tmp_path):
    """Gap 10 (DOC-02): _pdf_page_count counts both the spaced and no-space
    page-object spellings (the old single-spelling count returned 0 for the
    no-space form), subtracts the /Type /Pages tree node, and returns 0 for an
    empty file."""
    import kcs_core.dossier as d

    # no-space spelling counts (the old single-spelling count returned 0)
    no_space = tmp_path / "nospace.pdf"
    no_space.write_bytes(b"%PDF-1.4\n/Type/Page\n/Type/Page\n/Type/Pages\n")
    assert d._pdf_page_count(no_space) == 2

    # spaced spelling counts too
    spaced = tmp_path / "spaced.pdf"
    spaced.write_bytes(b"%PDF-1.4\n/Type /Page\n/Type /Page\n/Type /Pages\n")
    assert d._pdf_page_count(spaced) == 2

    # the tree node /Type /Pages is excluded (not counted as a page)
    tree_only = tmp_path / "tree.pdf"
    tree_only.write_bytes(b"%PDF-1.4\n/Type/Pages\n")
    assert d._pdf_page_count(tree_only) == 0

    # empty file returns 0
    empty = tmp_path / "empty.pdf"
    empty.write_bytes(b"")
    assert d._pdf_page_count(empty) == 0


def test_checking_workbook(tmp_path):
    """write_checking emits the three tidy sheets Theo lý trình / Khoảng AEA /
    Lớp K with the exact header contracts in checking_xlsx_expected.json;
    V_core cells are core-authored numbers while the adjacent V_check column is
    an Excel formula that never replaces V_core (DOC-03, D-14, D-15, D-16)."""
    from kcs_core.run import start_run
    from openpyxl import load_workbook

    expected = _load(CHECKING)
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_volume(run_dir, [(100.0, 30.0)])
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
    _seed_volume(run_dir, [(100.0, 30.0)])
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
    _seed_volume(run_dir, [(100.0, 30.0)])
    rc = main(
        [
            "dossier",
            "--checking",
            "--run", str(run_dir),
        ]
    )
    assert rc == 0
    printed = capsys.readouterr().out.strip()
    # the printed path is the default checking.xlsx under the tmp run (D-14)
    assert printed.endswith("checking.xlsx")
    assert Path(printed).exists()
    assert (run_dir / "dossier" / "checking.xlsx").exists()


def _seed_areas(run_dir, status):
    """Seed areas.json with one section kind carrying the given status."""
    (run_dir / "areas.json").write_text(
        json.dumps(
            {
                "sections": {
                    "sec-30087": {"kinds": {"k95": {"status": status}}}
                }
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def test_unclassified_kind_blocks(tmp_path):
    """Gap 9 (DOC-03): a section kind whose status is anything other than
    approved — the real unavailable status and excluded both — blocks the
    checking gate and yields a DRAFT workbook; all-approved kinds yield the
    official filename. D-17's current excluded-blocking is preserved, not
    reversed."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run
    from openpyxl import load_workbook

    # unavailable arm: the real status area.py emits for uncomputable kinds
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0)])
    _seed_areas(run_dir, "unavailable")
    reasons = d.checking_blocked(run_dir)
    assert any("sec-30087/k95" in r and "unavailable" in r for r in reasons)
    path = d.write_checking(run_dir)
    assert path.name == "checking-DRAFT.xlsx"
    assert path.exists()
    wb = load_workbook(path)
    assert any("DRAFT" in s for s in wb.sheetnames)

    # excluded arm: D-17's current excluded-blocking is preserved, not reversed
    run_dir2 = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir2, [("Km30+087", "100.00", "ok")])
    _seed_volume(run_dir2, [(100.0, 30.0)])
    _seed_areas(run_dir2, "excluded")
    assert any("excluded" in r for r in d.checking_blocked(run_dir2))

    # all-approved arm: clean kinds + clean remaining rows -> official filename
    run_dir3 = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir3, [("Km30+087", "100.00", "ok")])
    _seed_volume(run_dir3, [(100.0, 30.0)])
    _seed_areas(run_dir3, "approved")
    assert d.checking_blocked(run_dir3) == []
    path3 = d.write_checking(run_dir3)
    assert path3.name == "checking.xlsx"


def test_null_station_checking_blocked(tmp_path):
    """WR-02: a remaining.json row whose station is JSON null never raises
    AttributeError from checking_blocked; the row is reported as a reason and
    write_checking still produces a DRAFT workbook."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_volume(run_dir, [(100.0, 30.0)])
    (run_dir / "remaining.json").write_text(
        json.dumps(
            {
                "rows": [
                    {"station": None, "remaining_after_current": "100.00",
                     "status": "mismatch"}
                ]
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    reasons = d.checking_blocked(run_dir)
    assert isinstance(reasons, list)
    assert any("mismatch" in r for r in reasons)
    path = d.write_checking(run_dir)
    assert path.name == "checking-DRAFT.xlsx"
    assert path.exists()


def test_aea_numbers_and_alias_refusal(tmp_path):
    """Gap 12 / I8 (DOC-01/DOC-03): _fill_aea writes from_m/to_m as numeric
    cells (never text), and a remaining_volume.json whose intervals lack the
    remaining_after_current alias makes both _fill_aea and _remaining_intervals
    raise DossierError naming the missing series — never a first-series
    fallback."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run
    from openpyxl import load_workbook

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0)])
    out = tmp_path / "checking.xlsx"
    d.write_checking(run_dir, out, draft=False)
    wb = load_workbook(out)
    aea = wb["Khoảng AEA"]
    for row in aea.iter_rows(min_row=2):
        from_m = row[0].value
        to_m = row[1].value
        if from_m is None:
            continue
        assert isinstance(from_m, (int, float))
        assert isinstance(to_m, (int, float))

    # missing alias: _fill_aea refuses (via write_checking)
    run_dir2 = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir2, [("Km30+087", "100.00", "ok")])
    (run_dir2 / "remaining_volume.json").write_text(
        json.dumps(
            {
                "intervals": {
                    "bvtc": [
                        {
                            "from_m": "30000",
                            "to_m": "30100",
                            "length": "100",
                            "a1": "0",
                            "a2": "0",
                            "volume": "30",
                        }
                    ]
                }
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    with pytest.raises(d.DossierError) as ei:
        d.write_checking(run_dir2, tmp_path / "c2.xlsx", draft=False)
    assert "remaining_after_current" in str(ei.value)

    # missing alias: _remaining_intervals refuses (the fill projection path)
    rv = json.loads((run_dir2 / "remaining_volume.json").read_text(encoding="utf-8"))
    with pytest.raises(d.DossierError) as ei:
        d._remaining_intervals(rv)
    assert "remaining_after_current" in str(ei.value)


def test_atomic_ledger(tmp_path, monkeypatch):
    """I9: a pre-existing dossier_approvals.json with one token survives a
    failed write (os.replace raises once): the file content is unchanged, no
    stray temp files remain, and the next successful write appends without
    losing the first token. The same interrupted-write pattern is asserted for
    cell_diff.json."""
    import os
    from types import SimpleNamespace

    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    d.write_dossier_approvals(run_dir, {"gate": "first", "approved": True})
    ledger_path = run_dir / "dossier_approvals.json"
    before = ledger_path.read_text(encoding="utf-8")

    real_replace = os.replace
    calls = {"n": 0}

    def flaky_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError("simulated crash mid-write")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", flaky_replace)
    with pytest.raises(OSError):
        d.write_dossier_approvals(run_dir, {"gate": "second", "approved": True})

    # the original ledger is intact and no temp files remain
    assert ledger_path.read_text(encoding="utf-8") == before
    assert not list(run_dir.glob(".*.tmp"))

    # the next successful write appends without losing the first token
    d.write_dossier_approvals(run_dir, {"gate": "second", "approved": True})
    ledger = _load(ledger_path)
    assert [t["gate"] for t in ledger] == ["first", "second"]

    # cell_diff.json goes through the same atomic writer
    report = SimpleNamespace(
        first=SimpleNamespace(sheet="KL", ref="F13", core="2.00", excel="9.00"),
        diffs=[SimpleNamespace(sheet="KL", ref="F13", core="2.00", excel="9.00")],
    )
    d._write_cell_diff(run_dir, report)
    diff_path = run_dir / "dossier" / "cell_diff.json"
    before_cd = diff_path.read_text(encoding="utf-8")

    calls2 = {"n": 0}

    def flaky2(src, dst):
        calls2["n"] += 1
        if calls2["n"] == 1:
            raise OSError("simulated crash mid-write")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", flaky2)
    with pytest.raises(OSError):
        d._write_cell_diff(run_dir, report)
    assert diff_path.read_text(encoding="utf-8") == before_cd
    assert not list((run_dir / "dossier").glob(".*.tmp"))


# ---------------------------------------------------------------------------
# DOC-01 official XLSM fill (05-04): write gate, mapped projection, cell-diff
# block. fill_and_recalc is monkeypatched (Excel is the 05-05 live contract).
# ---------------------------------------------------------------------------


def _seed_remaining(run_dir, specs):
    """specs: list of (original_label, remaining_after, status). Metres and
    canonical_id come from parse_station of the original label (the real
    producer shape), never a fabricated grid — fill requests must describe the
    seeded stations honestly (CR-01)."""
    from kcs_core.station import Station, parse_station

    rows = []
    for orig, area, status in specs:
        st = parse_station(orig)
        assert isinstance(st, Station), f"seed label does not parse: {orig}"
        rows.append(
            {
                "station": {
                    "original": st.original,
                    "metres": str(st.metres),
                    "canonical_id": st.canonical_id,
                },
                "remaining_after_current": area,
                "status": status,
            }
        )
    (run_dir / "remaining.json").write_text(
        json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _seed_volume(run_dir, intervals):
    """intervals: list of (length, volume)."""
    rows = [
        {
            "from_m": "30000",
            "to_m": "30000",
            "length": str(length),
            "a1": "0",
            "a2": "0",
            "volume": str(volume),
        }
        for length, volume in intervals
    ]
    (run_dir / "remaining_volume.json").write_text(
        json.dumps(
            {
                "intervals": {"remaining_after_current": rows},
                "totals_displayed": {"remaining_after_current": "0"},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def _fake_fill_chain(monkeypatch, run_dir, k_class, start, end, cell_map, template, override=()):
    """Monkeypatch template selection/fingerprint, the dossier write gate, and
    the Excel COM boundary so fill_dossier runs hermetically and returns mapped
    derived values from mapped_projection (optionally overridden)."""
    import kcs_core.dossier as d
    import kcs_core.office as office
    import kcs_core.template_map as tm

    monkeypatch.setattr(tm, "select_template", lambda *a, **k: template)
    monkeypatch.setattr(
        tm, "fingerprint", lambda p: tm.Fingerprint.from_expected(cell_map)
    )
    monkeypatch.setattr(tm, "validate_fingerprint", lambda fp, exp: [])
    monkeypatch.setattr(d, "assert_dossier_writable", lambda *a, **k: None)

    def fake_fill(t, staging, writes, derived_refs):
        _, expected = d.mapped_projection(run_dir, k_class, start, end)
        results = {}
        for sheet, refs in (derived_refs or {}).items():
            results[sheet] = {}
            for r in refs:
                # written cells read back their written value (a clean fill);
                # derived cells read back the expected value
                if sheet in writes and r in writes[sheet]:
                    results[sheet][r] = writes[sheet][r]
                else:
                    results[sheet][r] = (expected.get(sheet) or {}).get(r)
        for sheet, ref, val in override:
            results.setdefault(sheet, {})[ref] = val
        staging.parent.mkdir(parents=True, exist_ok=True)
        staging.write_bytes(b"PK fake staged xlsm")
        return results

    monkeypatch.setattr(office, "fill_and_recalc", fake_fill)


def test_fill_blocks_on_diff(tmp_path, monkeypatch):
    """D-03/D-05: a mapped core-vs-Excel difference after recalc blocks
    promotion — fill_dossier raises DossierError, writes cell_diff.json with
    the first plus remaining diffs, keeps a DIAGNOSTIC-prefixed clone under
    dossier/staging, and writes no accepted .xlsm under dossier/."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok"), ("Km30+800", "200.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0), (100.0, 40.0)])
    template = tmp_path / "template.xlsm"
    template.write_bytes(b"dummy")
    _fake_fill_chain(
        monkeypatch, run_dir, "K95", "Km30+087", "Km30+800",
        _load(K95_FP), template, override=[("dtich", "D26", "999.00")],
    )

    with pytest.raises(d.DossierError) as ei:
        d.fill_dossier(run_dir, "rid-1", "K95", "Km30+087", "Km30+800", templates_root=tmp_path)
    message = str(ei.value)
    assert "dtich" in message and "D26" in message and "DIAGNOSTIC" in message

    diff = _load(run_dir / "dossier" / "cell_diff.json")
    assert diff["count"] >= 1
    assert diff["first"]["ref"] == "D26"
    assert diff["diffs"][0]["ref"] == "D26"

    staged = list((run_dir / "dossier" / "staging").glob("DIAGNOSTIC*.xlsm"))
    assert staged, "expected a DIAGNOSTIC staging clone on a mapped diff"
    # no accepted .xlsm is written directly under dossier/
    assert not list((run_dir / "dossier").glob("*.xlsm"))


def test_fill_clean_diff(tmp_path, monkeypatch):
    """D-03: when every mapped interval L/V and printed total agrees after
    round_report, fill_dossier returns a staging .xlsm, writes cell_diff.json
    with empty diffs, and writes no accepted stem under run_dir/dossier/."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok"), ("Km30+800", "200.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0), (100.0, 40.0)])
    template = tmp_path / "template.xlsm"
    template.write_bytes(b"dummy")
    _fake_fill_chain(
        monkeypatch, run_dir, "K95", "Km30+087", "Km30+800",
        _load(K95_FP), template,
    )

    staging = d.fill_dossier(run_dir, "rid-1", "K95", "Km30+087", "Km30+800", templates_root=tmp_path)
    assert staging.suffix == ".xlsm"
    assert staging.is_relative_to(run_dir / "dossier" / "staging")
    assert staging.name.startswith("DIAGNOSTIC")
    assert staging.exists()

    diff = _load(run_dir / "dossier" / "cell_diff.json")
    assert diff["first"] is None
    assert diff["count"] == 0
    assert diff["diffs"] == []
    assert not list((run_dir / "dossier").glob("*.xlsm"))


def test_clear_stale_mapped_inputs(tmp_path, monkeypatch):
    """D-04: out-of-range station/lift writable inputs are cleared to None,
    derived_formulas refs are never written, and stale sample rows on extra
    derived cells are mapped diffs (expected None, not a DossierError)."""
    import kcs_core.dossier as d
    import kcs_core.template_map as tm

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok")])  # one station in range
    _seed_volume(run_dir, [(100.0, 30.0)])
    # one K95 lift preview component, so one lift_input row is filled
    (run_dir / "previews").mkdir(parents=True, exist_ok=True)
    (run_dir / "previews" / "sec-30087.json").write_text(
        json.dumps(
            {"components": [{"k_class": "K95", "area": "12.50"}]},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    custom = {
        **_load(K95_FP),
        "writable_inputs": [
            {"sheet": "In HS", "ref": "B2", "role": "identity"},
            {"sheet": "Lýtrinh", "ref": "N4", "role": "station_input"},
            {"sheet": "Lýtrinh", "ref": "N5", "role": "station_input"},
            {"sheet": "Lýtrinh", "ref": "N6", "role": "station_input"},
            {"sheet": "KL", "ref": "I4", "role": "lift_input"},
            {"sheet": "KL", "ref": "I5", "role": "lift_input"},
        ],
        "derived_formulas": {
            "per_station_area": [
                {"sheet": "KL", "ref": "F13"},
                {"sheet": "KL", "ref": "F14"},
                {"sheet": "KL", "ref": "F15"},
            ],
            "interval_length": [{"sheet": "KL", "ref": "E16"}],
            "interval_volume": [{"sheet": "KL", "ref": "I16"}],
            "printed_total": [{"sheet": "dtich", "ref": "G77"}],
        },
    }
    monkeypatch.setattr(tm, "load_cell_map", lambda k: custom)
    writes, expected = d.mapped_projection(run_dir, "K95", "Km30+087", "Km30+087")

    # in-range station/lift inputs are filled row-by-row as numbers (metres via
    # canonical_id, areas via _num); extra rows are None (D-04)
    assert writes["Lýtrinh"]["N4"] == 30087.0
    assert writes["Lýtrinh"]["N5"] is None
    assert writes["Lýtrinh"]["N6"] is None
    assert writes["KL"]["I4"] == 12.5
    assert writes["KL"]["I5"] is None

    # a derived_formulas ref never appears as a writable input key (D-04)
    derived_refs = {c["ref"] for cells in custom["derived_formulas"].values() for c in cells}
    assert not (derived_refs & set(writes.get("KL", {})))

    # extra derived cells on cleared rows expect None in derived_expected
    assert expected["KL"]["F13"] == "100.00"
    assert expected["KL"]["F14"] is None
    assert expected["KL"]["F15"] is None

    # a leftover sample number on an extra-row derived ref is a mapped diff
    template = tmp_path / "template.xlsm"
    template.write_bytes(b"dummy")
    _fake_fill_chain(
        monkeypatch, run_dir, "K95", "Km30+087", "Km30+087",
        custom, template, override=[("KL", "F14", "99.00")],
    )
    with pytest.raises(d.DossierError) as ei:
        d.fill_dossier(run_dir, "rid-1", "K95", "Km30+087", "Km30+087", templates_root=tmp_path)
    assert "F14" in str(ei.value)
    diff = _load(run_dir / "dossier" / "cell_diff.json")
    assert diff["first"]["ref"] == "F14"


def test_fill_projection_metres(tmp_path):
    """Gap 3 (review C1/C2): mapped_projection writes numeric metres into
    station_input cells (never a station label string), numeric remaining areas
    into station_area cells, numeric start/end metres into the identity metres
    cells, and no DATA/PYC keys (project constants and VLOOKUP keys are never
    run data)."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok"), ("Km30+800", "200.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0), (100.0, 40.0)])
    writes, _ = d.mapped_projection(run_dir, "K95", "Km30+087", "Km30+800")

    # station_input cells carry numeric metres from canonical_id, never labels
    assert writes["Lýtrinh"]["N4"] == 30087.0
    assert writes["Lýtrinh"]["N5"] == 30800.0
    # station_area cells carry numeric remaining areas
    assert writes["Lýtrinh"]["O4"] == 100.0
    assert writes["Lýtrinh"]["O5"] == 200.0
    # identity metres cells carry numeric start/end metres
    assert writes["In HS"]["B2"] == 30087.0
    assert writes["In HS"]["D2"] == 30800.0
    assert writes["Muc luc"]["D2"] == 30087.0
    assert writes["Muc luc"]["E2"] == 30800.0
    # no DATA or PYC sheet is ever written (project constants / VLOOKUP keys)
    assert "DATA" not in writes
    assert "PYC" not in writes


def test_fill_identity_unmapped_raises(tmp_path, monkeypatch):
    """Gap 3 (review C2): a writable identity cell absent from the grounded
    lookup raises DossierError naming sheet and ref — no invented fallback value
    is ever written into a project-constant or VLOOKUP-key cell."""
    import kcs_core.dossier as d
    import kcs_core.template_map as tm

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+087", "100.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0)])
    custom = {
        **_load(K95_FP),
        "writable_inputs": [
            {"sheet": "DATA", "ref": "B2", "role": "identity"},
            {"sheet": "Lýtrinh", "ref": "N4", "role": "station_input"},
        ],
    }
    monkeypatch.setattr(tm, "load_cell_map", lambda k: custom)
    with pytest.raises(d.DossierError) as ei:
        d.mapped_projection(run_dir, "K95", "Km30+087", "Km30+087")
    assert "DATA" in str(ei.value) and "B2" in str(ei.value)


def test_data_beyond_mapped_refuses(tmp_path, monkeypatch):
    """Gap 4 (review C3): a run with more stations than mapped station rows, or
    more intervals than mapped interval_length refs, refuses before any COM call
    with a DossierError naming both counts."""
    import kcs_core.dossier as d
    import kcs_core.template_map as tm

    from kcs_core.run import start_run

    # a map with only 2 mapped station rows and 1 interval ref
    custom = {
        **_load(K95_FP),
        "writable_inputs": [
            {"sheet": "In HS", "ref": "B2", "role": "identity"},
            {"sheet": "Lýtrinh", "ref": "N4", "role": "station_input"},
            {"sheet": "Lýtrinh", "ref": "N5", "role": "station_input"},
        ],
        "derived_formulas": {
            **_load(K95_FP)["derived_formulas"],
            "interval_length": [{"sheet": "dtich", "ref": "C27"}],
        },
    }
    monkeypatch.setattr(tm, "load_cell_map", lambda k: custom)

    # 3 FILTERED stations (endpoints matching the request) > 2 mapped station
    # rows -> refuse naming both counts
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(
        run_dir,
        [("Km30+087", "100.00", "ok"), ("Km30+400", "200.00", "ok"), ("Km30+800", "300.00", "ok")],
    )
    _seed_volume(run_dir, [(100.0, 30.0)])
    with pytest.raises(d.DossierError) as ei:
        d.fill_dossier(run_dir, "rid-1", "K95", "Km30+087", "Km30+800", templates_root=tmp_path)
    assert "3 stations" in str(ei.value) and "2" in str(ei.value)

    # 2 intervals > 1 mapped interval ref -> refuse naming both counts
    run_dir2 = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(
        run_dir2, [("Km30+087", "100.00", "ok"), ("Km30+800", "300.00", "ok")]
    )
    _seed_volume(run_dir2, [(100.0, 30.0), (100.0, 40.0)])
    with pytest.raises(d.DossierError) as ei:
        d.fill_dossier(run_dir2, "rid-1", "K95", "Km30+087", "Km30+800", templates_root=tmp_path)
    assert "2 intervals" in str(ei.value) and "1" in str(ei.value)


def test_official_band_clips_wider_table(tmp_path, monkeypatch):
    """CR-01/D-04: a remaining.json wider than the requested range (the real
    reconcile_run producer shape) fills only the closed [start, end] band:
    out-of-range stations never reach writes["Lýtrinh"], the identity cells
    claim exactly the requested metres, extra mapped refs are cleared to None,
    and fill_dossier stays clean because the shortfall/derived guards and
    select_template station_count walk the FILTERED rows."""
    import kcs_core.dossier as d
    import kcs_core.template_map as tm

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(
        run_dir,
        [
            ("Km30+500", "10.00", "ok"),   # below the requested range
            ("Km30+620", "100.00", "ok"),  # first official station == start
            ("Km30+700", "150.00", "ok"),
            ("Km30+800", "200.00", "ok"),  # last official station == end
            ("Km31+000", "300.00", "ok"),  # above the requested range
        ],
    )
    _seed_volume(run_dir, [(100.0, 30.0), (100.0, 40.0)])
    writes, expected = d.mapped_projection(run_dir, "K95", "Km30+620", "Km30+800")

    # only the in-range stations are written, in chainage order
    assert writes["Lýtrinh"]["N4"] == 30620.0
    assert writes["Lýtrinh"]["N5"] == 30700.0
    assert writes["Lýtrinh"]["N6"] == 30800.0
    assert writes["Lýtrinh"]["O4"] == 100.0
    assert writes["Lýtrinh"]["O5"] == 150.0
    assert writes["Lýtrinh"]["O6"] == 200.0
    # no out-of-range canonical_id appears anywhere in the mapped band
    assert 30500.0 not in writes["Lýtrinh"].values()
    assert 31000.0 not in writes["Lýtrinh"].values()
    # extra mapped N/O refs beyond the filtered count are cleared to None (D-04)
    assert writes["Lýtrinh"]["N7"] is None
    assert writes["Lýtrinh"]["O7"] is None
    # identity cells carry the requested start/end metres via _num
    assert writes["In HS"]["B2"] == 30620.0
    assert writes["In HS"]["D2"] == 30800.0
    assert writes["Muc luc"]["D2"] == 30620.0
    assert writes["Muc luc"]["E2"] == 30800.0
    # derived expectations walk the same filtered rows (cell_diff can see it)
    assert expected["dtich"]["D26"] == "100.00"
    assert expected["dtich"]["D27"] == "150.00"
    assert expected["dtich"]["D28"] == "200.00"
    assert expected["dtich"]["D29"] is None

    # fill_dossier on the wider table: station_count is the filtered length,
    # so no 5-vs-29 style refusal and the fill stays clean
    template = tmp_path / "template.xlsm"
    template.write_bytes(b"dummy")
    _fake_fill_chain(
        monkeypatch, run_dir, "K95", "Km30+620", "Km30+800", _load(K95_FP), template
    )
    captured: dict = {}

    def capturing_select(*args, **kwargs):
        captured["station_count"] = kwargs.get("station_count")
        return template

    monkeypatch.setattr(tm, "select_template", capturing_select)
    staging = d.fill_dossier(
        run_dir, "rid-1", "K95", "Km30+620", "Km30+800", templates_root=tmp_path
    )
    assert staging.suffix == ".xlsm"
    assert captured["station_count"] == 3
    diff = _load(run_dir / "dossier" / "cell_diff.json")
    assert diff["count"] == 0


def test_closed_interval_includes_bounds(tmp_path):
    """DOC-01 adjacency: a remaining row whose metres equal start and one whose
    metres equal end both appear in the official writes (closed interval)."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+620", "100.00", "ok"), ("Km30+800", "200.00", "ok")])
    writes, _ = d.mapped_projection(run_dir, "K95", "Km30+620", "Km30+800")
    assert writes["Lýtrinh"]["N4"] == 30620.0
    assert writes["Lýtrinh"]["N5"] == 30800.0
    assert writes["Lýtrinh"]["O4"] == 100.0
    assert writes["Lýtrinh"]["O5"] == 200.0


def test_empty_filtered_range_refuses(tmp_path, monkeypatch):
    """CR-01 empty: remaining.json rows all sit outside [start, end];
    mapped_projection and fill_dossier raise DossierError and no DIAGNOSTIC
    xlsm is staged over an empty band."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+500", "10.00", "ok"), ("Km31+000", "300.00", "ok")])
    _seed_volume(run_dir, [(100.0, 30.0)])
    with pytest.raises(d.DossierError) as ei:
        d.mapped_projection(run_dir, "K95", "Km30+620", "Km30+800")
    assert "no remaining" in str(ei.value)

    template = tmp_path / "template.xlsm"
    template.write_bytes(b"dummy")
    _fake_fill_chain(
        monkeypatch, run_dir, "K95", "Km30+620", "Km30+800", _load(K95_FP), template
    )
    with pytest.raises(d.DossierError):
        d.fill_dossier(run_dir, "rid-1", "K95", "Km30+620", "Km30+800", templates_root=tmp_path)
    assert not list((run_dir / "dossier" / "staging").glob("DIAGNOSTIC*.xlsm"))


def test_range_endpoint_mismatch_refuses(tmp_path):
    """CR-01/D-03: in-range rows exist but the first or last filtered metres
    differ from the requested start/end metres (the 13-row / last-station-740
    shape) — the projection refuses instead of writing a band the cover does
    not span."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+620", "100.00", "ok"), ("Km30+740", "150.00", "ok")])
    with pytest.raises(d.DossierError) as ei:
        d.mapped_projection(run_dir, "K95", "Km30+620", "Km30+800")
    assert "does not span" in str(ei.value)


def test_unparseable_range_labels_refuse(tmp_path):
    """WR-01/D-02: unparseable --start/--end raise DossierError naming the
    labels from mapped_projection — identity cells are never written None."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(run_dir, [("Km30+620", "100.00", "ok")])
    with pytest.raises(d.DossierError) as ei:
        d.mapped_projection(run_dir, "K95", "abc", "def")
    message = str(ei.value)
    assert "abc" in message and "def" in message


def test_derived_band_shortfall_refuses(tmp_path, monkeypatch):
    """CR-01 band asymmetry: filtered stations above the derived
    per_station_area cell count refuse with both counts named, before any COM
    — stations beyond the derived band can never be written unchecked."""
    import kcs_core.dossier as d
    import kcs_core.template_map as tm

    from kcs_core.run import start_run

    custom = {
        **_load(K95_FP),
        "writable_inputs": [
            {"sheet": "In HS", "ref": "B2", "role": "identity"},
            {"sheet": "Lýtrinh", "ref": "N4", "role": "station_input"},
            {"sheet": "Lýtrinh", "ref": "N5", "role": "station_input"},
            {"sheet": "Lýtrinh", "ref": "N6", "role": "station_input"},
        ],
        "derived_formulas": {
            **_load(K95_FP)["derived_formulas"],
            "per_station_area": [
                {"sheet": "dtich", "ref": "D26"},
                {"sheet": "dtich", "ref": "D27"},
            ],
        },
    }
    monkeypatch.setattr(tm, "load_cell_map", lambda k: custom)

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(
        run_dir,
        [("Km30+620", "100.00", "ok"), ("Km30+700", "150.00", "ok"), ("Km30+800", "200.00", "ok")],
    )
    _seed_volume(run_dir, [(100.0, 30.0), (100.0, 40.0)])
    template = tmp_path / "template.xlsm"
    template.write_bytes(b"dummy")
    _fake_fill_chain(
        monkeypatch, run_dir, "K95", "Km30+620", "Km30+800", custom, template
    )

    with pytest.raises(d.DossierError) as ei:
        d.fill_dossier(run_dir, "rid-1", "K95", "Km30+620", "Km30+800", templates_root=tmp_path)
    message = str(ei.value)
    assert "3 stations" in message and "2" in message
    assert "per_station_area" in message
    assert not list((run_dir / "dossier" / "staging").glob("DIAGNOSTIC*.xlsm"))


def test_write_gate_dossier(tmp_path, monkeypatch):
    """D-09/D-17/T-05-01/T-05-03: assert_dossier_writable refuses locked runs,
    unresolved (blocked) checking rows, missing approvals, recorded-source and
    escaping output paths, and non-.xlsm suffixes."""
    import kcs_core.dossier as d

    from kcs_core.run import start_run

    # locked sources refuse (D-09)
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    manifest = _load(run_dir / "run.json")
    manifest["status"] = "locked"
    (run_dir / "run.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with pytest.raises(d.DossierError):
        d.assert_dossier_writable(run_dir, "rid-1", output_path=str(run_dir / "d.xlsm"))

    # checking_blocked reasons refuse before COM (D-17)
    blocked_run = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(blocked_run, [("Km30+087", "-5.00", "overrun")])
    with pytest.raises(d.DossierError) as ei:
        d.assert_dossier_writable(
            blocked_run, "rid-1", output_path=str(blocked_run / "d.xlsm")
        )
    assert any("blocked" in err for err in ei.value.errors)

    # no confirmed summaries -> assert_writable(AreaError) wraps as DossierError
    bare = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    with pytest.raises(d.DossierError) as ei:
        d.assert_dossier_writable(bare, "rid-1")
    assert ei.value.errors

    # output-path guard (approval + golden gates neutralised to reach it; the
    # shared assert_official_writable resolves both in kcs_core.golden_gate)
    monkeypatch.setattr(
        "kcs_core.golden_gate.assert_writable", lambda run_dir, range_id=None: None
    )
    monkeypatch.setattr(
        "kcs_core.golden_gate.verify_golden",
        lambda run_dir: {"passed": True, "mismatch_count": 0, "mismatches": [],
                          "fingerprint": "test"},
    )
    with pytest.raises(d.DossierError) as ei:
        d.assert_dossier_writable(
            bare, "rid-1", output_path=str(FIXTURE / "dummy_source.dwg")
        )
    assert "recorded source" in ei.value.errors[0]
    escape = bare.resolve().parent / "escape.xlsm"
    with pytest.raises(d.DossierError) as ei:
        d.assert_dossier_writable(bare, "rid-1", output_path=str(escape))
    assert "escapes" in ei.value.errors[0]
    with pytest.raises(d.DossierError) as ei:
        d.assert_dossier_writable(bare, "rid-1", output_path=str(bare / "ok.txt"))
    assert "xlsm" in ei.value.errors[0]
    assert d.assert_dossier_writable(bare, "rid-1", output_path=str(bare / "ok.xlsm")) is None


def test_cli_select(tmp_path, capsys, monkeypatch):
    """kcs dossier --select reads remaining.json/previews for station/lift
    counts, fingerprints the matching template (monkeypatched), prints the
    selected path and exits 0; a missing remaining.json surfaces as
    TemplateMapError and returns 1 (D-06)."""
    import kcs_core.template_map as tm

    from kcs_cli.main import main
    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    # a wider remaining.json (real reconcile_run shape) whose endpoints match
    # the request: --select must count the FILTERED rows, not the raw table
    _seed_remaining(
        run_dir,
        [
            ("Km30+087", "100.00", "ok"),
            ("Km30+500", "300.00", "ok"),
            ("Km30+800", "500.00", "ok"),
            ("Km31+000", "700.00", "ok"),
        ],
    )
    selected = tmp_path / "selected.xlsm"
    selected.write_bytes(b"dummy")

    captures = {"station_count": None, "lift_count": None}

    def fake_select(templates_root, k_class, start, end, explicit=None, station_count=0, lift_count=0):
        captures["station_count"] = station_count
        captures["lift_count"] = lift_count
        assert k_class == "K95"
        assert start == "Km30+087"
        return selected

    monkeypatch.setattr(tm, "select_template", fake_select)
    rc = main(
        [
            "dossier", "--select",
            "--run", str(run_dir),
            "--start", "Km30+087",
            "--end", "Km30+800",
            "--k-class", "K95",
            "--templates", str(tmp_path),
        ]
    )
    assert rc == 0
    assert capsys.readouterr().out.strip() == str(selected)
    assert captures["station_count"] == 3
    assert captures["lift_count"] == 0

    # a run with no remaining.json reports TemplateMapError and exits 1 (D-06)
    empty = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    rc = main(
        [
            "dossier", "--select",
            "--run", str(empty),
            "--start", "Km30+087",
            "--end", "Km30+800",
            "--k-class", "K95",
            "--templates", str(tmp_path),
        ]
    )
    assert rc == 1
    assert "no remaining.json" in capsys.readouterr().err


def test_select_template_live_map(tmp_path, monkeypatch):
    """Gap 1 (DOC-01): select_template auto-selects a unique exact match
    end-to-end against a synthetic .xlsm with the REAL fingerprint running (no
    monkeypatch of fingerprint/validate_fingerprint), via the expected param.
    load_cell_map is the map source (not the live inspection path) and is
    pointed at the synthetic map so fingerprint and the gate agree. A
    zero-exact-match range still demands an explicit path (D-06)."""
    import kcs_core.template_map as tm

    xlsx = _build_synthetic_workbook(
        tmp_path, filename="04-1 KCS K95 Km30+087 - Km30+800 dot 13 ok.xlsx"
    )
    xlsm = xlsx.with_suffix(".xlsm")
    xlsx.rename(xlsm)
    expected = _synthetic_expected()
    monkeypatch.setattr(tm, "load_cell_map", lambda k, expected=None: expected or _synthetic_expected())

    selected = tm.select_template(
        tmp_path, "K95", "Km30+087", "Km30+800",
        station_count=2, expected=expected,
    )
    assert selected == xlsm

    # zero exact match: nearest range refused, explicit demanded (D-06)
    with pytest.raises(tm.TemplateMapError) as ei:
        tm.select_template(
            tmp_path, "K95", "Km30+000", "Km30+620",
            station_count=2, expected=expected,
        )
    assert "explicit" in str(ei.value).lower()


def test_cli_select_uses_run_workspace_default(tmp_path, capsys, monkeypatch):
    """CLI selection defaults to the explicit run's workspace, not the repo
    tree, and surfaces the workspace-local missing-template result."""
    from kcs_cli.main import main
    from kcs_core import ops
    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(
        run_dir,
        [("Km30+087", "100.00", "ok"), ("Km30+800", "200.00", "ok")],
    )
    roots = []

    def no_template(root, *args, **kwargs):
        roots.append(Path(root))
        raise ops.template_map.TemplateMapError(["no workspace-local template matches"])

    monkeypatch.setattr(ops.template_map, "select_template", no_template)
    rc = main(
        [
            "dossier", "--select",
            "--run", str(run_dir),
            "--start", "Km30+087",
            "--end", "Km30+800",
            "--k-class", "K95",
        ]
    )
    assert rc == 1
    assert roots == [tmp_path]
    assert "workspace-local template" in capsys.readouterr().err


def test_dossier_counts_agreement(tmp_path):
    """Gap 5 (DOC-01): _dossier_counts(run_dir, k_class, start, end) counts the
    official (range-clipped) remaining rows and only matching k_class
    components, agreeing with dossier.lift_components and the fill's
    select_template station_count even on a wider remaining.json."""
    from kcs_core.dossier import lift_components
    from kcs_core.ops import _dossier_counts
    from kcs_core.run import start_run

    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    _seed_remaining(
        run_dir,
        [
            ("Km30+087", "100.00", "ok"),
            ("Km30+800", "500.00", "ok"),
            ("Km31+000", "700.00", "ok"),
        ],
    )
    previews = run_dir / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    (previews / "sec-30087.json").write_text(
        json.dumps(
            {
                "components": [
                    {"k_class": "K95", "area": "12.50"},
                    {"k_class": "K98", "area": "9.00"},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    station_count, lift_count = _dossier_counts(run_dir, "K95", "Km30+087", "Km30+800")
    assert station_count == 2
    assert lift_count == 1
    assert lift_count == len(lift_components(run_dir, "K95"))


def test_cli_manifest(tmp_path, capsys, monkeypatch):
    """kcs dossier --manifest and --approve-manifest are thin wrappers over
    build_manifest + manifest_token/write_dossier_approvals that print the
    resulting JSON paths and exit 0 (D-11)."""
    import kcs_core.dossier as d

    from kcs_cli.main import main
    from kcs_core.run import start_run

    order = _load(PRINT_SET)["order"]
    run_dir = start_run(tmp_path, [FIXTURE / "dummy_source.dwg"])
    staging_dir = run_dir / "dossier" / "staging"
    staging_dir.mkdir(parents=True, exist_ok=True)
    (staging_dir / "DIAGNOSTIC-1.xlsm").write_bytes(b"PK staged")
    template = tmp_path / "04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm"
    template.write_bytes(b"PK template")

    layout = [
        {"name": n, "print_area": "A1:E9", "page_count": 1, "paper": 9,
         "orientation": 1, "blank": False}
        for n in order
    ]
    monkeypatch.setattr(d.template_map, "print_set_from_macro", lambda t: order)
    monkeypatch.setattr(d.office, "inspect_print_layout", lambda staged, sheets: layout)

    rc = main(
        ["dossier", "--manifest", "--run", str(run_dir), "--template", str(template)]
    )
    assert rc == 0
    assert capsys.readouterr().out.strip().endswith("print_manifest.json")

    rc = main(
        ["dossier", "--approve-manifest", "--run", str(run_dir), "--reviewer", "QC1"]
    )
    assert rc == 0
    assert capsys.readouterr().out.strip().endswith("dossier_approvals.json")
    ledger = _load(run_dir / "dossier_approvals.json")
    assert any(t["gate"] == "print_manifest" for t in ledger)
