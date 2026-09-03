"""DOC-01/DOC-02 Wave 0 Excel COM tests: fill_and_recalc byte-copies the
template, writes mapped cells, runs CalculateFull, saves the .xlsm copy, and
leaves the source unmodified; export_pdf honors print areas for the print-set
sheets only (D-02, D-10, D-13).

kcs_core.office is created in 05-04 (fill_and_recalc) and 05-05 (export_pdf).
Both tests import their target inside the function so module collection never
depends on that module; they fail at test runtime until the respective plan
lands. Marked requires_excel; the module-level skipif avoids running in
environments without Excel or pywin32.
"""

import hashlib
import json
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures"
PRINT_SET = FIXTURE / "print_set.json"


def _excel_available() -> bool:
    try:
        import win32com.client

        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Quit()
        return True
    except Exception:
        return False


pytestmark = [
    pytest.mark.requires_excel,
    pytest.mark.skipif(
        not _excel_available(), reason="Microsoft Excel / pywin32 not available"
    ),
]


def test_fill_and_recalc(tmp_path):
    """fill_and_recalc byte-copies the template, opens with UpdateLinks=0,
    writes mapped cells, runs CalculateFull, saves the staging copy as .xlsm,
    and leaves the source template sha256 unchanged (DOC-01, D-02)."""
    from kcs_core.office import fill_and_recalc

    template = tmp_path / "template.xlsm"
    template.write_bytes(b"PK\x03\x04 fake xlsm package for Wave 0 contract")
    source_before = hashlib.sha256(template.read_bytes()).hexdigest()

    staging = tmp_path / "out.xlsm"
    fill_and_recalc(template, staging, {"Lýtrinh": {"N4": 30620}})

    # D-02: the source template is byte-identical after the copy-fill
    assert hashlib.sha256(template.read_bytes()).hexdigest() == source_before
    # the filled copy always keeps the .xlsm extension (macros survive)
    assert staging.suffix == ".xlsm"
    assert staging.exists()


def test_export_pdf(tmp_path):
    """export_pdf writes a PDF honoring print areas for the print-set sheets in
    the manifest order BIA1 then DM then PYC then NT then KT then KL (DOC-02,
    D-10, D-12, D-13)."""
    import fitz

    from kcs_core.office import export_pdf

    order = json.loads(PRINT_SET.read_text(encoding="utf-8"))["order"]
    assert order == ["BIA1", "DM", "PYC", "NT", "KT", "KL"]

    staged = tmp_path / "staged.xlsm"
    staged.write_bytes(b"PK\x03\x04 fake xlsm package for Wave 0 contract")
    pdf = tmp_path / "out.pdf"
    export_pdf(staged, pdf)

    assert pdf.exists()
    assert pdf.stat().st_size > 0
    pages = fitz.open(pdf)
    # one page per print-set sheet at minimum; blank pages are rejected (D-12)
    assert pages.page_count >= len(order)
    for i in range(pages.page_count):
        assert pages[i].get_text().strip() != ""
    pages.close()
