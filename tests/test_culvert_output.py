"""Phase 12 Wave 0: controlled culvert outputs (DOC-04..DOC-07, D-09..D-16).

The first body is the RESEARCH A1-A4 host probe: it decides the DRAFT marker
mechanism (openpyxl `oddHeader` vs a repeating banner row) before any export
code is written. It is the ONLY body here that carries `requires_excel` — the
mark is applied per function, never to the whole module, so the workbook-build
and gate bodies keep running on a machine without Excel.

Every import of `kcs_core.culvert_output` / `kcs_core.office` and of the later
Phase 12 ops lives INSIDE a test body so pytest collection succeeds while those
modules are still unwritten (Nyquist Wave 0, same discipline as
tests/test_culvert_takeoff.py). Bodies are never `xfail`: a body that cannot
pass yet still imports and calls the intended API and fails loudly until the
plan that owns it lands.

Fixtures are in-test synthetic run dirs; live `templates/` files are NEVER
expected answers (D-16) and no workbook digit is pinned as an approved number.
Run with PYTHONUTF8=1 (Vietnamese sheet names and headers, D-12/D-16).
"""

import json
import os
import unicodedata
from pathlib import Path

import pytest


def _require_excel() -> None:
    """Skip the current test when Excel/pywin32 is unavailable (function-scoped:
    the probe runs at test time, never at pytest collection, so collecting the
    suite never spawns Excel)."""
    try:
        import win32com.client

        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Quit()
    except Exception:
        pytest.skip("Microsoft Excel / pywin32 not available")


def _write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _source() -> dict:
    return {
        "kind": "xlsx_cell",
        "sheet": "KL",
        "address": "D4",
        "source_sha256": "a" * 64,
        "evidence_id": "e1",
        "field_id": "e1",
    }


def _row(row_id, group_id, component, scope_id, bvtc, takeoff, status, unresolved):
    return {
        "row_id": row_id,
        "group_id": group_id,
        "match_level": "line",
        "material": "C30",
        "component": component,
        "unit": "m3",
        "scope": {"scope_ids": [scope_id], "range": None},
        "bvtc": {"value": bvtc, "source": _source() if bvtc is not None else None},
        "takeoff": {
            "value": takeoff,
            "scope_id": scope_id,
            "formula": "rect_lwh_n",
            "rule_refs": {},
        },
        "adjustment": {"value": None, "decision_id": None, "note": "", "role": None},
        "after_adjustment": None,
        "difference": None,
        "status": status,
        "unresolved": list(unresolved),
    }


def _rows_run(tmp_path) -> Path:
    """A synthetic culvert run whose persisted rows.json holds one ok row and one
    pending row (REC-01 row shape, D-16). The helper never imports the module
    under test: Wave 0 collection stays green while culvert_output is unwritten."""
    from kcs_core.run import start_run

    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert output source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    _write_json(
        run_dir / "culvert" / "reconcile" / "rows.json",
        {
            "status": "proposed",
            "rows": [
                _row(
                    "rc-C30-body-aaaa1111",
                    "rcg-aaaa1111",
                    "body",
                    "c30-body-g1",
                    "10",
                    "10",
                    "ok",
                    [],
                ),
                _row(
                    "rc-C30-headwall-bbbb2222",
                    "rcg-bbbb2222",
                    "headwall",
                    "c30-headwall-g1",
                    None,
                    "2",
                    "pending",
                    [
                        "BVTC side missing: no bound BVTC cell for this identity "
                        "(REC-01)"
                    ],
                ),
            ],
        },
    )
    return run_dir


def _write_purchase(run_dir) -> Path:
    """A synthetic purchase.json beside the synthetic rows: one ok order row
    (material C30 over the takeoff basis, 10 -> +10 % -> /6 -> ROUND_UP -> 2)
    and one missing-rule row that must stay pending with a NULL quantity
    (DOC-05, D-07). The writer copies this file and recomputes nothing."""
    from kcs_core.culvert_reconcile import purchase_path

    pending = {
        "rule_id": None,
        "material": "C30",
        "spec": None,
        "unit": "m3",
        "basis": None,
        "base_qty": None,
        "waste_pct": None,
        "gross_qty": None,
        "stock_length": None,
        "stock_unit": None,
        "round_mode": None,
        "round_step": None,
        "purchase_qty": None,
        "remainder": None,
        "contributors": [],
        "status": "pending",
        "unresolved": ["no token_valid purchase rule table for this run"],
    }
    return _write_json(
        purchase_path(run_dir),
        {
            "status": "pending",
            "missing_rule": None,
            "rows": [
                {
                    "rule_id": "p1",
                    "material": "C30",
                    "spec": "be tong",
                    "unit": "m3",
                    "basis": "takeoff",
                    "base_qty": "10",
                    "waste_pct": "10",
                    "gross_qty": "11.0",
                    "stock_length": "6",
                    "stock_unit": "m",
                    "round_mode": "ROUND_UP",
                    "round_step": "1",
                    "purchase_qty": "2",
                    "remainder": "-1.0",
                    "contributors": ["rc-C30-body-aaaa1111"],
                    "status": "ok",
                    "unresolved": [],
                },
                dict(pending),
            ],
            "pending": [dict(pending)],
        },
    )


def _pdf(path: Path, text: str) -> Path:
    """A synthetic one-line pdf whose extracted text is `text`.

    DOC-06's content check reads the PAGE, so a whole-set fixture can exercise the
    gate without opening Excel — `test_doc06_export_pdf_and_content_check` covers
    the real host path. ASCII only: `culvert_output._in_text` compares as written
    AND accent-folded, so `Chua giai` satisfies the accented `Chưa giải` marker
    (RESEARCH A2)."""
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def _token(gate: str, summary: dict, **fields) -> dict:
    """A minimal approved ledger row over one content hash — the D-14/D-15 shape
    `profile.token_valid` and `audit._current_hashes` read."""
    from kcs_core.profile import summary_hash

    return {"approved": True, "gate": gate, "summary_hash": summary_hash(summary), **fields}


def _purchase_ok(run_dir) -> Path:
    """A purchase.json whose ONE group is settled: an accepted set is refused
    while any group is still pending (D-08), so the release fixtures need a table
    with no pending row."""
    from kcs_core.culvert_reconcile import purchase_path

    return _write_json(
        purchase_path(run_dir),
        {
            "status": "ok",
            "missing_rule": None,
            "rows": [
                {
                    "rule_id": "p1",
                    "material": "C30",
                    "spec": "be tong",
                    "unit": "m3",
                    "basis": "takeoff",
                    "base_qty": "10",
                    "waste_pct": "10",
                    "gross_qty": "11.0",
                    "stock_length": "6",
                    "stock_unit": "m",
                    "round_mode": "ROUND_UP",
                    "round_step": "1",
                    "purchase_qty": "2",
                    "remainder": "-1.0",
                    "contributors": ["rc-C30-body-aaaa1111"],
                    "status": "ok",
                    "unresolved": [],
                }
            ],
            "pending": [],
        },
    )


def _staging_set(run_dir, export_id="export-A", bad_purchase_pdf=False) -> Path:
    """Stage the four-file set of ONE export id: the two workbooks built OFFICIAL
    (draft=False), the two synthic PDFs, and the manifest that records them."""
    from kcs_core.culvert_output import (
        build_purchase_workbook,
        build_quantity_workbook,
        record_export,
        staging_dir,
    )

    staging = staging_dir(run_dir, export_id)
    staging.mkdir(parents=True, exist_ok=True)
    build_quantity_workbook(run_dir, staging / "quantity.xlsx", draft=False)
    build_purchase_workbook(run_dir, staging / "purchase.xlsx", draft=False)
    _pdf(staging / "quantity.pdf", "Chua giai rc-C30-body-aaaa1111")
    _pdf(
        staging / "purchase.pdf",
        "" if bad_purchase_pdf else "ROUND_UP takeoff C30",
    )
    return record_export(
        run_dir,
        export_id,
        draft=False,
        names={
            "quantity.xlsx": "quantity",
            "quantity.pdf": "quantity-pdf",
            "purchase.xlsx": "purchase",
            "purchase.pdf": "purchase-pdf",
        },
    )


def _release_payload(export_id, manifest) -> dict:
    """The D-15 step-2 payload as the plan writes it out: one export id and the
    recorded name + sha256 of every file, name-sorted. Built here independently of
    `culvert_output.release_payload` so a divergence fails the fixture loudly."""
    return {
        "export_id": export_id,
        "files": [
            {"name": entry["name"], "sha256": entry["sha256"]}
            for entry in sorted(manifest["files"], key=lambda entry: entry["name"])
        ],
    }


def _releasable_run(
    tmp_path, bad_purchase_pdf: bool = False, release_token: bool = True
) -> Path:
    """A synthetic culvert run whose D-14 whole-set conditions ALL hold: a closed
    and current reference set (step 1), approved purchase/conversion/rounding rule
    tables, a purchase.json with no pending row, a staged four-file set and — unless
    `release_token` is false, which leaves the run at step 1 only — the step-2
    `culvert_release` decision over its exact hashes.

    Every number is synthetic and no `templates/` file is read (D-16)."""
    run_dir = _rows_run(tmp_path)
    # D-15 step 1: the reference set is closed AND its token still hashes it.
    reference = {
        "status": "closed",
        "version": "synthetic-1",
        "rows": [],
        "mandatory_scope": {"components": [], "row_ids": []},
    }
    _write_json(run_dir / "culvert" / "reference.json", reference)
    ledger = [_token("culvert_reference", reference)]
    # D-13: every rule table the release leans on is approved-and-current.
    for kind, rules in (
        # The planted p1 carries the SAME PURCHASE_DECISION_FIELDS values
        # `_purchase_ok` writes into its settled row, so the settled path still
        # string-compares equal against the table that is approved now (D-08).
        (
            "purchase",
            [
                {
                    "rule_id": "p1",
                    "material": "C30",
                    "basis": "takeoff",
                    "waste_pct": "10",
                    "stock_length": "6",
                    "stock_unit": "m",
                    "round_mode": "ROUND_UP",
                    "round_step": "1",
                }
            ],
        ),
        ("conversion", [{"rule_id": "cv1", "unit": "m3"}]),
        ("rounding", [{"rule_id": "rd1", "places": 2, "mode": "ROUND_HALF_UP"}]),
    ):
        table = {"kind": kind, "rules": rules}
        _write_json(run_dir / "culvert" / "rules" / f"{kind}.json", table)
        ledger.append(_token("culvert_rule", table, kind=kind))
    _purchase_ok(run_dir)
    _staging_set(run_dir, bad_purchase_pdf=bad_purchase_pdf)
    if release_token:
        manifest = json.loads(
            (
                run_dir / "culvert" / "output" / "staging" / "export-A" / "export.json"
            ).read_text(encoding="utf-8")
        )
        payload = _release_payload("export-A", manifest)
        ledger.append(
            _token(
                "culvert_release",
                payload,
                export_id="export-A",
                action="culvert_output_release",
                canonical_payload=payload,
            )
        )
    _write_json(run_dir / "approvals.json", ledger)
    return run_dir


def _driver_run(tmp_path) -> Path:
    """A synthetic culvert run an engineer can actually walk to OFFICIAL (DOC-07,
    D-14, D-15, D-16): settled quantities (ONE ok row, no pending row), a closed
    and current reference set, the approved purchase/conversion/rounding rule
    tables, a settled purchase.json — and NO staged set and NO `culvert_release`
    row. The driver builds the set itself; nothing is pre-planted.

    Every number is synthetic and no `templates/` file is read (D-16)."""
    run_dir = _rows_run(tmp_path)
    _write_json(
        run_dir / "culvert" / "reconcile" / "rows.json",
        {
            "status": "proposed",
            "rows": [
                _row(
                    "rc-C30-body-aaaa1111",
                    "rcg-aaaa1111",
                    "body",
                    "c30-body-g1",
                    "10",
                    "10",
                    "ok",
                    [],
                )
            ],
        },
    )
    reference = {
        "status": "closed",
        "version": "synthetic-1",
        "rows": [],
        "mandatory_scope": {"components": [], "row_ids": []},
    }
    _write_json(run_dir / "culvert" / "reference.json", reference)
    ledger = [_token("culvert_reference", reference)]
    for kind, rules in (
        # The planted p1 carries the SAME PURCHASE_DECISION_FIELDS values
        # `_purchase_ok` writes into its settled row, so the settled path still
        # string-compares equal against the table that is approved now (D-08).
        (
            "purchase",
            [
                {
                    "rule_id": "p1",
                    "material": "C30",
                    "basis": "takeoff",
                    "waste_pct": "10",
                    "stock_length": "6",
                    "stock_unit": "m",
                    "round_mode": "ROUND_UP",
                    "round_step": "1",
                }
            ],
        ),
        ("conversion", [{"rule_id": "cv1", "unit": "m3"}]),
        ("rounding", [{"rule_id": "rd1", "places": 2, "mode": "ROUND_HALF_UP"}]),
    ):
        table = {"kind": kind, "rules": rules}
        _write_json(run_dir / "culvert" / "rules" / f"{kind}.json", table)
        ledger.append(_token("culvert_rule", table, kind=kind))
    _purchase_ok(run_dir)
    _write_json(run_dir / "approvals.json", ledger)
    return run_dir


@pytest.mark.requires_excel
def test_host_probe_oddheader_a3_print_area(tmp_path):
    """RESEARCH A1-A4 probe: an openpyxl-written `oddHeader`, a banner cell in
    row 1, the print area, A3 landscape and an accented header must survive
    `office.export_pdf` (SaveAs FileFormat 57) into the produced PDF. A1 decides
    the DRAFT marker mechanism for DOC-07: if the header text does not reach the
    PDF, culvert_output falls back to the repeating banner row inside
    print_title_rows. A2 decides the content-check tolerance for DOC-06."""
    _require_excel()
    import pymupdf
    from openpyxl import Workbook

    from kcs_core import office

    wb = Workbook()
    ws = wb.active
    ws.title = "Đối chiếu"
    ws["A1"] = "DRAFT BANNER"
    ws["B1"] = "giữ tiêu đề khi sang trang"
    ws["A2"] = "Đối chiếu"
    ws["B2"] = "10"
    ws["C2"] = "12"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = 8  # A3 (D-12)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_area = "A1:C3"
    ws.print_title_rows = "1:2"
    ws.oddHeader.center.text = "DRAFT"
    xlsx = tmp_path / "probe.xlsx"
    wb.save(str(xlsx))
    pdf = tmp_path / "probe.pdf"

    office.export_pdf(xlsx, pdf, print_sheets=["Đối chiếu"])

    assert pdf.is_file() and pdf.stat().st_size > 0
    doc = pymupdf.open(str(pdf))
    try:
        text = "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()
    # A1: EITHER marker is enough; both are written so a silent header drop
    # still leaves the banner row on paper (RESEARCH A1).
    assert "DRAFT" in text or "DRAFT BANNER" in text, (
        "neither the oddHeader nor the banner row reached the PDF (RESEARCH A1)"
    )
    # A2: record which form the accented header takes; never assert a tolerance
    # the host does not provide.
    if "Đối chiếu" in text:
        accent = "accented"
    else:
        folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        assert "Doi chieu" in folded, (
            "neither the accented header nor its ASCII fold is in the PDF text "
            "(RESEARCH A2)"
        )
        accent = "ascii-folded"
    _write_json(
        tmp_path / "host_probe.json",
        {
            "a1_header_survives": "DRAFT" in text,
            "a1_banner_survives": "DRAFT BANNER" in text,
            "a2_accent": accent,
            "a3_excel_com": "available",
            "a4_print_layout": {"orientation": "landscape", "paper_size": 8},
        },
    )
    # tmp_path is removed by pytest: no probe artifact is left behind.


def test_doc04_quantity_workbook(tmp_path):
    """DOC-04: the quantity workbook is a NEW .xlsx whose summary sheet leads,
    whose reconciliation sheet carries both sides with their locators, and which
    carries the detail and appendix material a printed page can be checked
    against. An existing path and a .xlsm suffix are refused (T-12-01)."""
    from openpyxl import load_workbook

    from kcs_core.culvert_output import OutputError, build_quantity_workbook

    run_dir = _rows_run(tmp_path)
    out = run_dir / "culvert" / "output" / "quantity.xlsx"
    with pytest.raises(OutputError):
        build_quantity_workbook(run_dir, run_dir / "culvert" / "output" / "bad.xlsm")
    built = build_quantity_workbook(run_dir, draft=True)
    assert built.suffix == ".xlsx"
    with pytest.raises(OutputError):
        build_quantity_workbook(run_dir, built, draft=True)
    with pytest.raises(OutputError):
        build_quantity_workbook(run_dir, out, draft=True)
    out.write_bytes(b"sentinel")
    with pytest.raises(OutputError):
        build_quantity_workbook(run_dir, out, draft=True)
    wb = load_workbook(built)
    try:
        # D-10: summary first, then the reconciliation, then the detail and the
        # appendix a printed row is checked against (12-05 owns the full set).
        assert {"Tổng hợp", "Đối chiếu", "Chi tiết", "Phụ lục"} <= set(wb.sheetnames)
    finally:
        wb.close()


def test_doc04_purchase_workbook(tmp_path):
    """DOC-04/DOC-05/D-09: the second workbook is the purchase/order book — its
    own .xlsx, copied from purchase.json and never recomputed, sharing ONE
    export id with the quantity book. No sheet of it labels a column BVTC or
    bóc tách, no sheet of the quantity book carries an order count, a pending
    row keeps a JSON null quantity rather than a 0, and a missing purchase.json
    is refused by name instead of defaulted."""
    from openpyxl import load_workbook

    from kcs_core.culvert_output import (
        OutputError,
        build_purchase_workbook,
        build_quantity_workbook,
    )

    run_dir = _rows_run(tmp_path)
    with pytest.raises(OutputError) as refused:
        build_purchase_workbook(run_dir, draft=True)
    assert "purchase" in str(refused.value)  # names the missing artefact

    _write_purchase(run_dir)

    with pytest.raises(OutputError):
        build_purchase_workbook(
            run_dir, run_dir / "culvert" / "output" / "out.xlsm", draft=True
        )
    built = build_purchase_workbook(run_dir, draft=True)
    assert built.suffix == ".xlsx" and "DRAFT" in built.stem
    with pytest.raises(OutputError):
        build_purchase_workbook(run_dir, built, draft=True)
    with pytest.raises(OutputError):
        build_purchase_workbook(
            run_dir, run_dir / "culvert" / "output" / "purchase.xlsx", draft=True
        )

    wb = load_workbook(built)
    try:
        assert {"Vật tư", "Phụ lục", "Chưa giải"} <= set(wb.sheetnames)
        for name in wb.sheetnames:
            ws = wb[name]
            assert "DRAFT" in (ws.oddHeader.center.text or ""), name
            assert ws.page_setup.paperSize == 8, name
            assert ws.page_setup.orientation == "landscape", name
            labels = [str(c.value or "") for c in ws[2]]  # banner row, then header
            assert not [x for x in labels if "BVTC" in x or "bóc tách" in x], labels
        headers = [str(c.value or "") for c in wb["Vật tư"][2]]
        qty_col = headers.index("Số mua (đề xuất)")
        by_rule = {
            str(row[0].value or ""): row for row in wb["Vật tư"].iter_rows(min_row=3)
        }
        assert by_rule["p1"][qty_col].value == 2.0
        assert by_rule[""][qty_col].value is None  # pending: never a 0
        chua_giai = "\n".join(
            "\t".join(str(c.value if c.value is not None else "") for c in row)
            for row in wb["Chưa giải"].iter_rows()
        )
        assert "no token_valid purchase rule table" in chua_giai
    finally:
        wb.close()

    quantity = build_quantity_workbook(run_dir, draft=True)
    qwb = load_workbook(quantity)
    try:
        doi_chieu = [str(c.value or "") for c in qwb["Đối chiếu"][2]]
        assert not [x for x in doi_chieu if "Số mua" in x or "purchase" in x]
    finally:
        qwb.close()

    from kcs_core.ops import op_culvert_output_build

    env = op_culvert_output_build(str(run_dir))
    assert env["status"] == "paused" and env["data"]["draft"] is True
    staging = (
        run_dir / "culvert" / "output" / "staging" / env["data"]["export_id"]
    )
    manifest = json.loads((staging / "export.json").read_text(encoding="utf-8"))
    assert {f["kind"] for f in manifest["files"]} == {"quantity", "purchase"}
    for entry in manifest["files"]:
        assert (staging / entry["name"]).is_file(), entry


def test_doc05_purchase_pending_missing_field(tmp_path):
    """DOC-05 / D-07: a purchase rule row missing waste, stock length or the
    rounding mode stays pending and NAMES the missing field — never a default
    0 %, a default stock length or a default ROUNDUP."""
    from kcs_core.ops import op_culvert_purchase_compute
    from kcs_core.takeoff import RULE_KINDS

    assert "purchase" in RULE_KINDS
    env = op_culvert_purchase_compute(str(_rows_run(tmp_path)))
    assert env["status"] in {"paused", "blocked"}
    assert env["data"]["pending"]


def test_doc05_purchase_rule_gate(tmp_path):
    """DOC-05 / D-08: the purchase rule table is a rule kind of its own — its
    approval writes a culvert_rule row and the audit classifies that token
    effective on the stored table (Pitfall 5)."""
    from kcs_core.audit import _current_hashes, classify_decisions
    from kcs_core.ops import op_culvert_rule_approve, op_culvert_rule_propose
    from kcs_core.profile import summary_hash

    run_dir = _rows_run(tmp_path)
    op_culvert_rule_propose(
        str(run_dir),
        "purchase",
        rules=[
            {
                "rule_id": "p1",
                "material": "C30",
                "spec": "be tong thuong pham",
                "unit": "m3",
                "basis": "takeoff",
                "waste_pct": None,
                "stock_length": None,
                "round_mode": None,
                "round_step": None,
            }
        ],
    )
    env = op_culvert_rule_approve(str(run_dir), "purchase", "Tran Thi Lan")
    assert env["status"] == "ok"
    stored = json.loads(
        (run_dir / "culvert" / "rules" / "purchase.json").read_text(encoding="utf-8")
    )
    rows = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    history = classify_decisions({"approvals": rows}, _current_hashes(run_dir))
    effective = [h for h in history if h.get("decision") == "effective"]
    assert any(h.get("summary_hash") == summary_hash(stored) for h in effective)


@pytest.mark.requires_excel
def test_doc06_pdf_matches_workbook(tmp_path):
    """DOC-06: the PDF comes from the OUTPUT workbook through Excel COM only,
    with the print areas preserved, and its extracted text contains the key row
    strings of that workbook (no raster diff, no page-count-only check)."""
    _require_excel()
    import pymupdf

    from kcs_core import office
    from kcs_core.culvert_output import build_quantity_workbook

    run_dir = _rows_run(tmp_path)
    xlsx = build_quantity_workbook(run_dir, draft=True)
    pdf = xlsx.with_suffix(".pdf")
    office.export_pdf(xlsx, pdf, print_sheets=["Tổng hợp", "Đối chiếu", "Chưa giải"])
    doc = pymupdf.open(str(pdf))
    try:
        text = "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()
    assert "c30-body-g1" in text or "C30" in text


def test_doc06_no_xlsm_save(tmp_path):
    """DOC-06 / Pitfall 3: no Phase 12 code path points openpyxl at a .xlsm and
    none of the two new modules opens anything under templates/ (the KCS XLSM
    route stays Excel COM)."""
    from kcs_core import culvert_output

    src = Path(culvert_output.__file__).read_text(encoding="utf-8")
    body = src.replace(culvert_output.__doc__ or "", "")
    assert ".xlsm" in body  # the refusal is written down
    assert "templates" not in body  # never a template path
    assert "openpyxl" in src  # a NEW workbook is the only writer
    from kcs_core.culvert_output import OutputError, build_quantity_workbook

    run_dir = _rows_run(tmp_path)
    with pytest.raises(OutputError):
        build_quantity_workbook(
            run_dir, run_dir / "culvert" / "output" / "out.xlsm", draft=True
        )

    # the exporter is never pointed at a non-.xlsx staged file either: only the
    # NEW output workbooks are converted, and no path here opens a template
    from kcs_core.culvert_output import export_workbooks_pdf, staging_dir

    staging = staging_dir(run_dir, "synthetic-1")
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "export.json").write_text(
        json.dumps(
            {
                "export_id": "synthetic-1",
                "draft": True,
                "files": [{"name": "out.xlsm", "kind": "quantity", "sha256": ""}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(OutputError):
        export_workbooks_pdf(run_dir, "synthetic-1")


def test_doc06_source_unchanged(tmp_path):
    """DOC-06: a full workbook build leaves every recorded source byte-identical
    — the output is a new file, never a rewrite of the input (D-09)."""
    from kcs_core.run import sha256_file

    from kcs_core.culvert_output import build_quantity_workbook

    run_dir = _rows_run(tmp_path)
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    before = {s["path"]: sha256_file(Path(s["path"])) for s in run["sources"]}
    build_quantity_workbook(run_dir, draft=True)
    after = {p: sha256_file(Path(p)) for p in before}
    assert before == after


def test_doc06_output_export_flags(tmp_path):
    """DOC-06/D-15: both drivers reach the export through the SAME op — the CLI
    has one --output-export switch and one --export-id selector, and neither
    driver carries a skip/force/bypass escape (T-12-04)."""
    flags = _cli_flags()
    assert "--output-export" in flags and "--export-id" in flags
    assert not [f for f in flags if "force" in f or "skip" in f or "bypass" in f]


@pytest.mark.requires_excel
def test_doc06_export_pdf_and_content_check(tmp_path):
    """DOC-06/DOC-07/D-09: op_culvert_output_build then op_culvert_output_export
    produce the two PDFs of ONE export id through office.export_pdf, and each
    PDF is read back against the workbook it came from — the DRAFT marker, the
    Chưa giải list and an identity token are ON the paper. The recorded set
    carries all four file hashes, the sources stay byte-identical, and a second
    export of the same set is refused rather than overwritten."""
    _require_excel()
    import pymupdf

    from kcs_core.culvert_output import (
        OutputError,
        content_check,
        export_workbooks_pdf,
        staging_dir,
    )
    from kcs_core.ops import op_culvert_output_build, op_culvert_output_export
    from kcs_core.run import sha256_file

    run_dir = _rows_run(tmp_path)
    _write_purchase(run_dir)
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    before = {s["path"]: sha256_file(Path(s["path"])) for s in run["sources"]}

    built = op_culvert_output_build(str(run_dir))
    assert built["status"] == "paused", built
    export_id = built["data"]["export_id"]
    env = op_culvert_output_export(str(run_dir), export_id)
    assert env["status"] == "ok", env
    assert {c["kind"] for c in env["data"]["checks"]} == {"quantity", "purchase"}
    assert all(
        c["draft"] and c["unresolved"] and c["tokens"] for c in env["data"]["checks"]
    )

    staging = staging_dir(run_dir, export_id)
    manifest = json.loads((staging / "export.json").read_text(encoding="utf-8"))
    assert {f["kind"] for f in manifest["files"]} == {
        "quantity",
        "purchase",
        "quantity-pdf",
        "purchase-pdf",
    }
    for entry in manifest["files"]:
        assert sha256_file(staging / entry["name"]) == entry["sha256"], entry

    doc = pymupdf.open(str(staging / "quantity-DRAFT.pdf"))
    try:
        text = "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    assert "DRAFT" in text  # the marker reaches paper, not only the file name
    assert "rc-C30-body-aaaa1111" in text  # an identity of the workbook
    assert "chua giai" in folded.lower()  # the unresolved list is printed too

    assert {p: sha256_file(Path(p)) for p in before} == before  # D-09: read-only
    with pytest.raises(OutputError):
        export_workbooks_pdf(run_dir, export_id)  # never overwrite a pdf
    assert content_check(staging / "purchase-DRAFT.xlsx", staging / "purchase-DRAFT.pdf")


def test_doc07_draft_markers(tmp_path):
    """DOC-07 / D-16: DRAFT is IN the workbook, not only in the filename — every
    sheet carries a DRAFT page header, a banner row repeats on paper, the Chưa
    giải sheet lists exactly the unresolved rows, and the reconciliation columns
    label đề xuất apart from đã duyệt."""
    from openpyxl import load_workbook

    from kcs_core.culvert_output import build_quantity_workbook

    run_dir = _rows_run(tmp_path)
    out = build_quantity_workbook(run_dir, draft=True)
    assert out.suffix == ".xlsx"
    assert "DRAFT" in out.stem
    wb = load_workbook(out)
    try:
        assert {"Tổng hợp", "Đối chiếu", "Chưa giải"} <= set(wb.sheetnames)
        for name in wb.sheetnames:
            ws = wb[name]
            assert "DRAFT" in (ws.oddHeader.center.text or ""), name
            assert ws.print_title_rows, name  # banner + header repeat on paper
            assert ws.page_setup.paperSize == 8, name  # A3 (D-12)
            assert ws.page_setup.orientation == "landscape", name
        headers = [str(c.value or "") for c in wb["Đối chiếu"][2]]
        assert any("đề xuất" in h for h in headers)
        assert any("đã duyệt" in h for h in headers)
        chua_giai = "\n".join(
            "\t".join(str(c.value or "") for c in row)
            for row in wb["Chưa giải"].iter_rows()
        )
        assert "rc-C30-headwall-bbbb2222" in chua_giai
        assert "rc-C30-body-aaaa1111" not in chua_giai  # an ok row is not listed
    finally:
        wb.close()


def _cli_flags() -> list[str]:
    """Every option string of the whole kcs parser tree."""
    import argparse

    from kcs_cli.main import build_parser

    flags: list[str] = []

    def walk(p):
        for action in p._actions:
            flags.extend(action.option_strings)
            if isinstance(action, argparse._SubParsersAction):
                for sub in action.choices.values():
                    walk(sub)

    walk(build_parser())
    return flags


def test_doc07_official_gate(tmp_path):
    """DOC-07 / D-14: while any culvert condition is unresolved the build is a
    DRAFT and the op reports paused; there is no force/skip flag on the CLI
    parser that could turn it official (T-12-04)."""
    from kcs_core.ops import op_culvert_output_build

    env = op_culvert_output_build(str(_rows_run(tmp_path)))
    assert env["status"] == "paused"
    assert env["data"]["draft"] is True
    assert not [f for f in _cli_flags() if "force" in f or "skip" in f]


def test_doc07_driver_path_release(tmp_path):
    """DOC-07 / D-14 / D-15 / D-16: the shared op reaches OFFICIAL with nothing
    planted. Draft is settled quantities/reference/purchase — never "this set has
    not been released yet" — so the build is non-DRAFT, and the release op writes
    its OWN `culvert_release` decision over the staged hashes before promoting."""
    from kcs_core.culvert_output import (
        record_export,
        release_payload,
        staging_dir,
    )
    from kcs_core.ops import op_culvert_output_build, op_culvert_output_release
    from kcs_core.profile import token_valid

    run_dir = _driver_run(tmp_path)
    built = op_culvert_output_build(str(run_dir))
    assert built["status"] == "ok", built
    assert built["data"]["draft"] is False
    export_id = built["data"]["export_id"]
    staging = staging_dir(run_dir, export_id)
    assert (staging / "quantity.xlsx").is_file()
    assert (staging / "purchase.xlsx").is_file()
    assert not list(staging.glob("*DRAFT*"))  # D-16: the name is not a draft name

    # The PDF half is host-faked here; record_export ADDS it to the SAME set with
    # the build envelope's own draft flag (never flipped by the fixture).
    _pdf(staging / "quantity.pdf", "Chua giai rc-C30-body-aaaa1111")
    _pdf(staging / "purchase.pdf", "ROUND_UP takeoff C30")
    record_export(
        run_dir,
        export_id,
        draft=bool(built["data"]["draft"]),
        names={"quantity.pdf": "quantity-pdf", "purchase.pdf": "purchase-pdf"},
    )

    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert not [row for row in ledger if row.get("gate") == "culvert_release"]

    env = op_culvert_output_release(str(run_dir), export_id, "Tran Thi Lan")
    assert env["status"] == "ok", env
    accepted = run_dir / "culvert" / "output" / export_id
    assert (accepted / "export.json").is_file()

    manifest = json.loads((staging / "export.json").read_text(encoding="utf-8"))
    payload = release_payload(export_id, manifest)
    written = [
        row
        for row in json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
        if row.get("gate") == "culvert_release"
    ]
    assert len(written) == 1  # the op's own row, not a planted one
    assert token_valid(written[0], payload)


def test_doc07_driver_path_pending_purchase_sentinel(tmp_path):
    """DOC-07 / D-08 / D-14 / D-16: an engineer who computed purchase too early —
    no ok demand, no approved purchase rule — and then settled every OTHER
    condition without recomputing still cannot reach OFFICIAL. compute_purchase
    records the no-rule sentinel in `pending` only (rows stays empty), so the
    DRAFT and release predicates must read the file-level status and the pending
    set, not rows alone. This body never calls `_purchase_ok` and never
    recomputes purchase after the rule is approved: that is the hole it pins."""
    from kcs_core.culvert_output import draft_blockers, record_export, staging_dir
    from kcs_core.culvert_reconcile import compute_purchase
    from kcs_core.ops import op_culvert_output_build, op_culvert_output_release

    run_dir = _rows_run(tmp_path)
    # (a) only the pending headwall is on the table: no ok demand at all.
    _write_json(
        run_dir / "culvert" / "reconcile" / "rows.json",
        {
            "status": "proposed",
            "rows": [
                _row(
                    "rc-C30-headwall-bbbb2222",
                    "rcg-bbbb2222",
                    "headwall",
                    "c30-headwall-g1",
                    None,
                    "2",
                    "pending",
                    [
                        "BVTC side missing: no bound BVTC cell for this identity "
                        "(REC-01)"
                    ],
                )
            ],
        },
    )

    # (b) no approved rule table and no ok demand: the sentinel lands in pending.
    payload = compute_purchase(run_dir)
    assert payload["rows"] == [], payload
    assert payload["status"] == "pending", payload
    assert payload["pending"], payload
    assert any(
        "no token_valid purchase rule table" in " ".join(entry.get("unresolved") or [])
        for entry in payload["pending"]
    ), payload

    # (c) settle the quantity side so no reconcile row can be the blocker.
    _write_json(
        run_dir / "culvert" / "reconcile" / "rows.json",
        {
            "status": "proposed",
            "rows": [
                _row(
                    "rc-C30-body-aaaa1111",
                    "rcg-aaaa1111",
                    "body",
                    "c30-body-g1",
                    "10",
                    "10",
                    "ok",
                    [],
                )
            ],
        },
    )
    # (d) step 1 closed and current, every rule table approved — purchase.json is
    #     left exactly as compute_purchase wrote it, never recomputed.
    reference = {
        "status": "closed",
        "version": "synthetic-1",
        "rows": [],
        "mandatory_scope": {"components": [], "row_ids": []},
    }
    _write_json(run_dir / "culvert" / "reference.json", reference)
    ledger = [_token("culvert_reference", reference)]
    for kind, rules in (
        # The planted p1 carries the SAME PURCHASE_DECISION_FIELDS values
        # `_purchase_ok` writes into its settled row, so the settled path still
        # string-compares equal against the table that is approved now (D-08).
        (
            "purchase",
            [
                {
                    "rule_id": "p1",
                    "material": "C30",
                    "basis": "takeoff",
                    "waste_pct": "10",
                    "stock_length": "6",
                    "stock_unit": "m",
                    "round_mode": "ROUND_UP",
                    "round_step": "1",
                }
            ],
        ),
        ("conversion", [{"rule_id": "cv1", "unit": "m3"}]),
        ("rounding", [{"rule_id": "rd1", "places": 2, "mode": "ROUND_HALF_UP"}]),
    ):
        table = {"kind": kind, "rules": rules}
        _write_json(run_dir / "culvert" / "rules" / f"{kind}.json", table)
        ledger.append(_token("culvert_rule", table, kind=kind))
    _write_json(run_dir / "approvals.json", ledger)

    # (e) an unsettled purchase table keeps the whole build DRAFT.
    built = op_culvert_output_build(str(run_dir))
    assert built["status"] == "paused", built
    assert built["data"]["draft"] is True, built
    export_id = built["data"]["export_id"]
    staging = staging_dir(run_dir, export_id)
    assert (staging / "purchase-DRAFT.xlsx").is_file()
    reasons = draft_blockers(run_dir)
    assert reasons, "an unsettled purchase pending/status is not a draft reason"
    assert any(
        "no token_valid purchase rule table" in reason or "pending" in reason
        for reason in reasons
    ), reasons

    # (f) the PDF half is host-faked; the recorded set keeps the build's own flag.
    _pdf(staging / "quantity.pdf", "Chua giai rc-C30-body-aaaa1111")
    _pdf(staging / "purchase.pdf", "ROUND_UP takeoff C30")
    record_export(
        run_dir,
        export_id,
        draft=bool(built["data"]["draft"]),
        names={"quantity.pdf": "quantity-pdf", "purchase.pdf": "purchase-pdf"},
    )

    # (g) and it cannot be promoted OFFICIAL.
    env = op_culvert_output_release(str(run_dir), export_id, "Tran Thi Lan")
    assert env["status"] == "paused", env
    assert not (run_dir / "culvert" / "output" / export_id / "export.json").exists()
    written = [
        row
        for row in json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
        if row.get("gate") == "culvert_release"
    ]
    assert written == []


def test_doc07_driver_path_stale_purchase_rule(tmp_path):
    """DOC-07 / D-08 / D-14 / D-16: a purchase table computed under a purchase rule
    that has since been RE-APPROVED with a different decision field is still an
    unsettled table. The engineer re-proposes and re-approves the SAME rule_id with
    one field changed (waste_pct 10 -> 0) and never recomputes, so purchase.json
    keeps the old digits — nothing in the artefact says it is stale. The DRAFT and
    OFFICIAL predicates must therefore compare the persisted ok row against the
    table that is approved NOW. This body never calls `_purchase_ok` (that fixture
    plants a settled table matching the OLD fields) and never recomputes purchase
    after the re-approve: that is the hole it pins."""
    from kcs_core.culvert_output import draft_blockers, record_export, staging_dir
    from kcs_core.culvert_reconcile import compute_purchase
    from kcs_core.ops import (
        op_culvert_output_build,
        op_culvert_output_release,
        op_culvert_rule_approve,
        op_culvert_rule_propose,
    )

    run_dir = _rows_run(tmp_path)
    # (a) only the ok body is on the table, so quantity cannot be the blocker.
    _write_json(
        run_dir / "culvert" / "reconcile" / "rows.json",
        {
            "status": "proposed",
            "rows": [
                _row(
                    "rc-C30-body-aaaa1111",
                    "rcg-aaaa1111",
                    "body",
                    "c30-body-g1",
                    "10",
                    "10",
                    "ok",
                    [],
                )
            ],
        },
    )

    # (b) step 1 closed and current, conversion/rounding approved. No purchase
    #     table is planted: it is proposed and approved below, the way an engineer
    #     actually grounds a rule (D-07).
    reference = {
        "status": "closed",
        "version": "synthetic-1",
        "rows": [],
        "mandatory_scope": {"components": [], "row_ids": []},
    }
    _write_json(run_dir / "culvert" / "reference.json", reference)
    ledger = [_token("culvert_reference", reference)]
    for kind, rules in (
        ("conversion", [{"rule_id": "cv1", "unit": "m3"}]),
        ("rounding", [{"rule_id": "rd1", "places": 2, "mode": "ROUND_HALF_UP"}]),
    ):
        table = {"kind": kind, "rules": rules}
        _write_json(run_dir / "culvert" / "rules" / f"{kind}.json", table)
        ledger.append(_token("culvert_rule", table, kind=kind))
    _write_json(run_dir / "approvals.json", ledger)

    # (c) a FULL p1: every PURCHASE_DECISION_FIELDS value is grounded, so
    #     compute_purchase writes an ok row instead of a pending one. A pending
    #     row here would mean the fixture had not isolated this gap (D-07).
    p1 = {
        "rule_id": "p1",
        "material": "C30",
        "spec": "be tong",
        "unit": "m3",
        "basis": "takeoff",
        "waste_pct": "10",
        "stock_length": "6",
        "stock_unit": "m",
        "round_mode": "ROUND_UP",
        "round_step": "1",
    }
    proposed = op_culvert_rule_propose(str(run_dir), "purchase", rules=[dict(p1)])
    assert proposed["status"] == "ok", proposed
    approved = op_culvert_rule_approve(str(run_dir), "purchase", "Tran Thi Lan")
    assert approved["status"] == "ok", approved

    # (d) the table is computed and settled under p1.
    payload = compute_purchase(run_dir)
    assert payload["status"] == "ok", payload
    assert payload["pending"] == [], payload
    assert [
        (row["status"], row["waste_pct"], row["purchase_qty"])
        for row in payload["rows"]
    ] == [("ok", "10", "2")], payload

    # (e) the SAME rule_id is re-approved with ONE decision field changed, and
    #     purchase is never recomputed. waste 0 with stock 6 still rounds to the
    #     same 2, so the disagreement — not a changed digit — is the gap.
    reproposed = op_culvert_rule_propose(
        str(run_dir), "purchase", rules=[{**p1, "waste_pct": "0"}]
    )
    assert reproposed["status"] == "ok", reproposed
    reapproved = op_culvert_rule_approve(str(run_dir), "purchase", "Tran Thi Lan")
    assert reapproved["status"] == "ok", reapproved
    stored = json.loads(
        (run_dir / "culvert" / "reconcile" / "purchase.json").read_text(encoding="utf-8")
    )
    assert stored["rows"][0]["waste_pct"] == "10", stored  # never rewritten

    # (f) the re-approve left a current culvert_rule token over the NEW table; the
    #     reference/conversion/rounding tokens from (b) still stand.
    # (g) the whole build stays DRAFT and names the superseded table.
    built = op_culvert_output_build(str(run_dir))
    assert built["status"] == "paused", built
    assert built["data"]["draft"] is True, built
    export_id = built["data"]["export_id"]
    staging = staging_dir(run_dir, export_id)
    assert (staging / "purchase-DRAFT.xlsx").is_file()
    reasons = draft_blockers(run_dir)
    assert any("different purchase rule table" in reason for reason in reasons), reasons

    # (h) the PDF half is host-faked; the recorded set keeps the build's own flag.
    _pdf(staging / "quantity.pdf", "Chua giai rc-C30-body-aaaa1111")
    _pdf(staging / "purchase.pdf", "ROUND_UP takeoff C30")
    record_export(
        run_dir,
        export_id,
        draft=bool(built["data"]["draft"]),
        names={"quantity.pdf": "quantity-pdf", "purchase.pdf": "purchase-pdf"},
    )

    # (i) and the whole set cannot be promoted OFFICIAL.
    env = op_culvert_output_release(str(run_dir), export_id, "Tran Thi Lan")
    assert env["status"] == "paused", env
    assert not (run_dir / "culvert" / "output" / export_id / "export.json").exists()
    written = [
        row
        for row in json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
        if row.get("gate") == "culvert_release"
    ]
    assert written == []


def test_doc07_driver_path_json_number_zero(tmp_path):
    """DOC-07 / D-07 / D-08 / D-14 / D-16: a currently-approved purchase rule whose
    `waste_pct` is the JSON NUMBER 0 — the shape `--rules` json.loads and the MCP
    `list[dict]` payload actually produce — is a CURRENT decision, not a missing
    one. D-07 forbids defaulting a MISSING waste to 0 %; it does not forbid an
    explicit 0 %. `compute_purchase` grounds it (`not in (None, "")`) and persists
    `"0"`, so the DRAFT/OFFICIAL compare must treat only None as empty — otherwise
    the whole set can never leave DRAFT and the recompute the reason names cannot
    clear it. Nothing is pre-planted here (the settled-path fixture plants
    STRINGS) and purchase is never recomputed after the approve: the integer-0
    table IS the point."""
    from kcs_core.culvert_output import draft_blockers, record_export, staging_dir
    from kcs_core.culvert_reconcile import compute_purchase
    from kcs_core.ops import (
        op_culvert_output_build,
        op_culvert_output_release,
        op_culvert_rule_approve,
        op_culvert_rule_propose,
    )

    run_dir = _rows_run(tmp_path)
    # (a) only the ok body is on the table, so quantity cannot be the blocker.
    _write_json(
        run_dir / "culvert" / "reconcile" / "rows.json",
        {
            "status": "proposed",
            "rows": [
                _row(
                    "rc-C30-body-aaaa1111",
                    "rcg-aaaa1111",
                    "body",
                    "c30-body-g1",
                    "10",
                    "10",
                    "ok",
                    [],
                )
            ],
        },
    )

    # (b) step 1 closed and current, conversion/rounding approved. No purchase
    #     table is planted: it is proposed and approved below, the way an engineer
    #     actually grounds a rule (D-07).
    reference = {
        "status": "closed",
        "version": "synthetic-1",
        "rows": [],
        "mandatory_scope": {"components": [], "row_ids": []},
    }
    _write_json(run_dir / "culvert" / "reference.json", reference)
    ledger = [_token("culvert_reference", reference)]
    for kind, rules in (
        ("conversion", [{"rule_id": "cv1", "unit": "m3"}]),
        ("rounding", [{"rule_id": "rd1", "places": 2, "mode": "ROUND_HALF_UP"}]),
    ):
        table = {"kind": kind, "rules": rules}
        _write_json(run_dir / "culvert" / "rules" / f"{kind}.json", table)
        ledger.append(_token("culvert_rule", table, kind=kind))
    _write_json(run_dir / "approvals.json", ledger)

    # (c) a FULL p1 whose decision fields are JSON NUMBERS where a number is legal
    #     (D-07): waste_pct 0, stock_length 6, round_step 1. A pending row here
    #     would mean the fixture had not isolated this gap.
    p1 = {
        "rule_id": "p1",
        "material": "C30",
        "spec": "be tong",
        "unit": "m3",
        "basis": "takeoff",
        "waste_pct": 0,
        "stock_length": 6,
        "stock_unit": "m",
        "round_mode": "ROUND_UP",
        "round_step": 1,
    }
    proposed = op_culvert_rule_propose(str(run_dir), "purchase", rules=[dict(p1)])
    assert proposed["status"] == "ok", proposed
    approved = op_culvert_rule_approve(str(run_dir), "purchase", "Tran Thi Lan")
    assert approved["status"] == "ok", approved

    # (d) the table computes and settles: an explicit 0 % is grounded, not missing.
    payload = compute_purchase(run_dir)
    assert payload["status"] == "ok", payload
    assert payload["pending"] == [], payload
    assert [
        (row["status"], row["waste_pct"], row["purchase_qty"])
        for row in payload["rows"]
    ] == [("ok", "0", "2")], payload

    # (e) no re-propose, no re-approve, no recompute: the approve persisted the
    #     caller list as given, so the CURRENT table's waste_pct is still the int 0.
    stored_rule = json.loads(
        (run_dir / "culvert" / "rules" / "purchase.json").read_text(encoding="utf-8")
    )
    assert stored_rule["rules"][0]["waste_pct"] == 0, stored_rule
    assert isinstance(stored_rule["rules"][0]["waste_pct"], int), stored_rule

    # (f) the whole build is OFFICIAL — no different-table / recompute reason.
    reasons = draft_blockers(run_dir)
    assert not [r for r in reasons if "different purchase rule table" in r], reasons
    built = op_culvert_output_build(str(run_dir))
    assert built["status"] == "ok", built
    assert built["data"]["draft"] is False, built
    export_id = built["data"]["export_id"]
    staging = staging_dir(run_dir, export_id)
    assert (staging / "purchase.xlsx").is_file()
    assert not list(staging.glob("*DRAFT*"))

    # (g) the PDF half is host-faked; record_export ADDS it to the SAME set with
    #     the build envelope's own draft flag (never flipped by the fixture).
    _pdf(staging / "quantity.pdf", "Chua giai rc-C30-body-aaaa1111")
    _pdf(staging / "purchase.pdf", "ROUND_UP takeoff C30")
    record_export(
        run_dir,
        export_id,
        draft=bool(built["data"]["draft"]),
        names={"quantity.pdf": "quantity-pdf", "purchase.pdf": "purchase-pdf"},
    )

    # (h) and the whole set promotes OFFICIAL through the shared op.
    env = op_culvert_output_release(str(run_dir), export_id, "Tran Thi Lan")
    assert env["status"] == "ok", env
    assert (run_dir / "culvert" / "output" / export_id / "export.json").is_file()
    written = [
        row
        for row in json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
        if row.get("gate") == "culvert_release"
    ]
    assert len(written) == 1, written


def test_doc07_purchase_field_compare_is_none_as_empty():
    """DOC-07 / D-07 / D-08: inside the shared `_purchase_unsettled` compare, ONLY
    None (or the empty string) is empty. A grounded JSON number 0 / 0.0 is present
    and equal to the persisted `"0"`; a missing or empty rule value still disagrees,
    and so does the 12-09 string CR-02 pair. No boolean-False case and no
    stock_length/round_step zero: those are not documented purchase-field shapes
    (`_quantize_purchase` refuses a zero step, so no ok row can carry one)."""
    from kcs_core.culvert_output import _purchase_unsettled

    row = {
        "rule_id": "p1",
        "material": "C30",
        "status": "ok",
        "basis": "takeoff",
        "waste_pct": "0",
        "stock_length": "6",
        "stock_unit": "m",
        "round_mode": "ROUND_UP",
        "round_step": "1",
    }
    base = {
        "rule_id": "p1",
        "material": "C30",
        "basis": "takeoff",
        "waste_pct": 0,
        "stock_length": 6,
        "stock_unit": "m",
        "round_mode": "ROUND_UP",
        "round_step": 1,
    }
    purchase = {"status": "ok", "rows": [dict(row)], "pending": []}

    def reasons(**overrides) -> list[str]:
        table = {"kind": "purchase", "rules": [{**base, **overrides}]}
        return _purchase_unsettled(purchase, table)

    assert reasons() == []  # JSON number 0 -> the persisted "0"
    assert reasons(waste_pct=0.0) == []  # 0.0 -> the persisted "0"
    for stale_case in ({"waste_pct": None}, {"waste_pct": ""}, {"waste_pct": "10"}):
        stale = reasons(**stale_case)
        assert any(
            "different purchase rule table" in reason for reason in stale
        ), (stale_case, stale)


def test_doc07_token_valid_missing_hash():
    """DOC-07 / D-15 / T-12-05: a ledger dict that carries no stored hash field
    fails CLOSED — an approved row over nothing licenses nothing and the lookup
    never raises."""
    from kcs_core.culvert_output import release_payload
    from kcs_core.profile import summary_hash, token_valid

    payload = release_payload("export-A", {"export_id": "export-A", "files": []})
    assert token_valid({"approved": True}, payload) is False
    assert token_valid({"approved": True, "summary_hash": None}, payload) is False
    assert token_valid({"summary_hash": summary_hash(payload)}, payload) is False
    assert token_valid({"approved": True, "summary_hash": summary_hash(payload)}, payload)


def test_doc07_whole_set(tmp_path):
    """DOC-07 / D-14: release is whole-set — one failed member promotes nothing
    and the set stays paused with its staged artefacts listed."""
    from kcs_core.ops import op_culvert_release

    env = op_culvert_release(str(_rows_run(tmp_path)), confirm=False)
    assert env["status"] in {"paused", "blocked"}
    assert env["checkpoints"]


def test_doc07_two_step(tmp_path):
    """DOC-07 / D-15: a closed reference set alone never licenses an official
    release — the release token is a second, separate decision over the actual
    staged file hashes."""
    from kcs_core.ops import op_culvert_release, op_culvert_reference_close

    run_dir = _rows_run(tmp_path)
    _write_json(
        run_dir / "culvert" / "reference.json",
        {"status": "closed", "version": "synthetic-1", "rows": []},
    )
    op_culvert_reference_close(str(run_dir), "Tran Thi Lan")
    env = op_culvert_release(str(run_dir), confirm=True)
    assert env["status"] in {"paused", "blocked", "error"}


def test_doc07_promote_whole_set(tmp_path):
    """DOC-07 / D-14: promote_set copies the released four-file staged set into
    ONE accepted set that carries the export id, records the sha256 of every
    member it wrote, and never overwrites an accepted set — a second promotion
    under the same id lands in -2 with the first set byte-identical."""
    from kcs_core.culvert_output import accepted_set, promote_set
    from kcs_core.run import sha256_file

    run_dir = _releasable_run(tmp_path)
    base = run_dir / "culvert" / "output" / "export-A"
    base.mkdir(parents=True)
    (base / "quantity.xlsx").write_bytes(b"an earlier accepted set")  # never replaced

    out = promote_set(run_dir, "export-A", "Tran Thi Lan", "cli")
    assert len(out) == 6
    assert {path.parent.name for path in out} == {"export-A-2"}
    assert (base / "quantity.xlsx").read_bytes() == b"an earlier accepted set"

    current = accepted_set(run_dir, "export-A")
    assert current is not None and current.name == "export-A-2"
    assert len([p for p in current.iterdir() if p.is_file()]) == 6
    manifest = json.loads((current / "export.json").read_text(encoding="utf-8"))
    assert manifest["export_id"] == "export-A" and manifest["draft"] is False
    assert {entry["name"] for entry in manifest["files"]} == {
        "quantity.xlsx",
        "quantity.pdf",
        "purchase.xlsx",
        "purchase.pdf",
        "audit.json",
    }
    for entry in manifest["files"]:
        assert sha256_file(current / entry["name"]) == entry["sha256"], entry


def test_doc07_promote_all_or_nothing(tmp_path):
    """DOC-07 / D-14 / T-12-01: one failed member promotes NOTHING. A pdf that is
    not the printed form of its workbook refuses the whole set — the other pair
    being fine does not promote a part of it."""
    from kcs_core.culvert_output import OutputError, promote_set

    run_dir = _releasable_run(tmp_path, bad_purchase_pdf=True)
    with pytest.raises(OutputError) as refused:
        promote_set(run_dir, "export-A", "Tran Thi Lan", "cli")
    assert "purchase" in str(refused.value)
    assert not [p for p in (run_dir / "culvert" / "output").iterdir() if p.name.startswith("export-A")]


def test_doc07_promote_by_export_id(tmp_path):
    """DOC-07 / Pitfall 8: the set is selected by the recorded export id — a
    sibling staging directory with a much newer clock time is never picked up,
    and the promoted files come from the id that was asked for."""
    from kcs_core.culvert_output import promote_set

    run_dir = _releasable_run(tmp_path)
    newer = run_dir / "culvert" / "output" / "staging" / "export-Z"
    newer.mkdir(parents=True)
    manifest = newer / "export.json"
    manifest.write_text(
        json.dumps({"export_id": "export-Z", "draft": False, "files": []}),
        encoding="utf-8",
    )
    os.utime(manifest, (10**9, 10**9))  # a clock time no other file can reach

    out = promote_set(run_dir, "export-A", "Tran Thi Lan", "cli")
    assert {path.parent.name for path in out} == {"export-A"}
    assert all(path.is_file() and path.stat().st_size > 0 for path in out)


def test_doc07_release_two_step_token(tmp_path):
    """DOC-07 / D-15: step 1 licenses nothing, and step 2 is the release op's own
    decision over the staged set's OWN hashes — with no planted ledger row the
    first release writes that decision and promotes the whole set, and rewriting
    one staged member stale-dates it again."""
    from kcs_core.audit import _current_hashes, _decision_key, classify_decisions
    from kcs_core.ops import op_culvert_output_release
    from kcs_core.profile import summary_hash, token_valid

    run_dir = _releasable_run(tmp_path, release_token=False)
    staging = run_dir / "culvert" / "output" / "staging" / "export-A"
    manifest = json.loads((staging / "export.json").read_text(encoding="utf-8"))
    payload = _release_payload("export-A", manifest)
    accepted = run_dir / "culvert" / "output" / "export-A"

    # No planted row: the op writes the step-2 decision itself and releases.
    env = op_culvert_output_release(str(run_dir), "export-A", "Tran Thi Lan")
    assert env["status"] == "ok", env
    assert (accepted / "export.json").is_file()
    written = [
        row
        for row in json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
        if row.get("gate") == "culvert_release"
    ]
    assert len(written) == 1
    decision = written[0]
    assert token_valid(decision, payload)
    assert _decision_key("approvals", decision) == "culvert:release:export-A"

    # A re-export rewrites one member: the decision no longer covers the set.
    assert _current_hashes(run_dir)["culvert:release:export-A"] == summary_hash(payload)
    (staging / "quantity.xlsx").write_bytes(b"re-exported bytes")
    refreshed = _current_hashes(run_dir)
    assert refreshed.get("culvert:release:export-A") != summary_hash(payload)
    assert classify_decisions({"approvals": [decision]}, refreshed)[0]["decision"] == "stale"
    env = op_culvert_output_release(str(run_dir), "export-A", "Tran Thi Lan")
    assert env["status"] == "paused"
    assert any("changed since export" in reason for reason in env["data"]["blockers"])
    assert not (run_dir / "culvert" / "output" / "export-A-2").exists()


def test_doc07_release_pending_purchase_group(tmp_path):
    """DOC-07 / D-08 / D-14: ONE settled purchase group does not license the set.
    A second, pending group keeps the release paused, names it, and leaves both
    the accepted output and the ledger untouched."""
    from kcs_core.ops import op_culvert_output_release

    run_dir = _releasable_run(tmp_path)
    purchase_path = run_dir / "culvert" / "reconcile" / "purchase.json"
    purchase = json.loads(purchase_path.read_text(encoding="utf-8"))
    assert purchase["rows"][0]["status"] == "ok"
    purchase["rows"].append(
        {
            "rule_id": "p2",
            "material": "C25",
            "status": "pending",
            "unresolved": ["loss allowance not recorded"],
        }
    )
    _write_json(purchase_path, purchase)

    env = op_culvert_output_release(str(run_dir), "export-A", "Tran Thi Lan")
    assert env["status"] == "paused"
    assert any("p2 is pending" in reason for reason in env["data"]["blockers"])
    assert not (run_dir / "culvert" / "output" / "export-A").exists()
    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert len([row for row in ledger if row.get("gate") == "culvert_release"]) == 1


def test_doc07_release_requires_reviewer(tmp_path):
    """DOC-07 / D-14 / T-12-05: a release with no named reviewer is an error that
    promotes nothing — the driver cannot type the approval on the caller's
    behalf, and the CLI exposes no flag that would."""
    from kcs_core.ops import op_culvert_output_release

    run_dir = _releasable_run(tmp_path)
    env = op_culvert_output_release(str(run_dir), "export-A", None)
    assert env["status"] == "error"
    assert not (run_dir / "culvert" / "output" / "export-A").exists()

    env = op_culvert_output_release(str(run_dir), None, "Tran Thi Lan")
    assert env["status"] == "error"
    assert "--export-id" in env["errors"][0]

    assert "--output-release" in _cli_flags()
    assert "--skip-release" not in _cli_flags() and "--force" not in _cli_flags()


@pytest.mark.anyio
async def test_doc07_no_bypass(tmp_path):
    """DOC-07: no CLI flag and no MCP tool offers a bypass of the output gate —
    the gate lives in the shared op layer, so neither driver can reach around
    it (T-12-04)."""
    from kcs_mcp.server import mcp as kcs_server
    from mcp.shared.memory import create_connected_server_and_client_session

    flags = _cli_flags()
    assert not [f for f in flags if "force" in f or "skip" in f or "bypass" in f]

    async with create_connected_server_and_client_session(kcs_server) as session:
        listing = await session.list_tools()
    tools = [t.name for t in listing.tools]
    assert not [t for t in tools if "force" in t or "bypass" in t]
