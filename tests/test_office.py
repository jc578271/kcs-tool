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
import shutil
import zipfile
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures"
PRINT_SET = FIXTURE / "print_set.json"


def _templates_root() -> Path:
    return Path(__file__).resolve().parents[1] / "templates"


def _sample_xlsm(parent_contains: str) -> Path | None:
    """First sample .xlsm under templates/ whose parent folder contains the
    given label (e.g. 'Dap nen K95' for K95, 'Dap K98' for K98). Excel lock
    files (~$) are skipped."""
    root = _templates_root()
    if not root.is_dir():
        return None
    for p in root.rglob("*.xlsm"):
        if "~$" in p.name or parent_contains not in str(p.parent):
            continue
        return p
    return None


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


def _has_vba_part(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as z:
            return "xl/vbaProject.bin" in z.namelist()
    except (zipfile.BadZipFile, OSError):
        return False


def test_fill_and_recalc(tmp_path):
    """fill_and_recalc byte-copies the template, opens with UpdateLinks=0,
    writes mapped cells, runs CalculateFull, saves the staging copy as .xlsm,
    and leaves the source template sha256 unchanged (DOC-01, D-02).

    The live path needs a real .xlsm to open in Excel, so a sample K95 .xlsm is
    copied from the local templates/ tree when present; otherwise the test is
    skipped (Excel is present but no sample template is committed)."""
    from kcs_core.office import fill_and_recalc

    sample = _sample_xlsm("Dap nen K95")
    if sample is None:
        pytest.skip("no sample K95 .xlsm under templates/")

    template = tmp_path / "template.xlsm"
    shutil.copy2(sample, template)
    source_before = hashlib.sha256(template.read_bytes()).hexdigest()

    staging = tmp_path / "out.xlsm"
    fill_and_recalc(template, staging, {"Lýtrinh": {"N4": 30620}})

    # D-02: the source template is byte-identical after the copy-fill
    assert hashlib.sha256(template.read_bytes()).hexdigest() == source_before
    # the filled copy always keeps the .xlsm extension (macros survive)
    assert staging.suffix == ".xlsm"
    assert staging.exists()
    assert staging.stat().st_size > 0


def test_clone_package_parts(tmp_path):
    """After fill_and_recalc the staged copy still carries the source's
    xl/vbaProject.bin package part (when the source has one) and keeps a
    non-empty print_area on each print-set sheet BIA1/DM/PYC/NT/KT/KL
    (DOC-01, D-02). Prefers a K98 sample so vbaProject.bin is present."""
    import openpyxl

    from kcs_core.office import fill_and_recalc

    sample = _sample_xlsm("Dap K98") or _sample_xlsm("Dap nen K95")
    if sample is None:
        pytest.skip("no sample .xlsm under templates/")

    src_has_vba = _has_vba_part(sample)
    template = tmp_path / "t.xlsm"
    shutil.copy2(sample, template)
    staging = tmp_path / "out.xlsm"
    fill_and_recalc(template, staging, {})

    with zipfile.ZipFile(staging) as z:
        names = z.namelist()
    assert ("xl/vbaProject.bin" in names) == src_has_vba

    wb = openpyxl.load_workbook(staging, keep_vba=True, data_only=False)
    try:
        for sheet in ("BIA1", "DM", "PYC", "NT", "KT", "KL"):
            ws = wb[sheet]
            assert ws.print_area, f"{sheet} print area missing"
    finally:
        wb.close()


def test_export_pdf(tmp_path):
    """export_pdf writes a PDF honoring print areas for the print-set sheets in
    the manifest order BIA1 then DM then PYC then NT then KT then KL (DOC-02,
    D-10, D-12, D-13). A real sample .xlsm is used so Excel can open a valid
    workbook; page count and non-empty pages are checked with pymupdf."""
    import fitz

    from kcs_core.office import export_pdf

    order = json.loads(PRINT_SET.read_text(encoding="utf-8"))["order"]
    assert order == ["BIA1", "DM", "PYC", "NT", "KT", "KL"]

    sample = _sample_xlsm("Dap nen K95")
    if sample is None:
        pytest.skip("no sample K95 .xlsm under templates/")

    staged = tmp_path / "staged.xlsm"
    shutil.copy2(sample, staged)
    pdf = tmp_path / "out.pdf"
    export_pdf(staged, pdf, order)

    assert pdf.exists()
    assert pdf.stat().st_size > 0
    pages = fitz.open(pdf)
    # one page per print-set sheet at minimum; blank pages are rejected (D-12)
    assert pages.page_count >= len(order)
    for i in range(pages.page_count):
        assert pages[i].get_text().strip() != ""
    pages.close()
