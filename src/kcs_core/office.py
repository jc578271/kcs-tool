"""DOC-01 Excel COM boundary (D-02): the ONLY module that touches Excel COM.

fill_and_recalc byte-copies a K95/K98 .xlsm template with shutil.copy2,
opens the copy with UpdateLinks=0 (T-05-04), writes only mapped writable
input/identity cells, runs a full Application.CalculateFull, reads the mapped
derived cells, saves the .xlsm copy, and leaves the source template
byte-identical (D-02, DOC-01, T-05-01).

Host/core split (CLAUDE.md): this module owns native Excel open/write/recalc/
save; it never imports openpyxl and never contains domain rules. OSError /
RuntimeError are raised on COM failure; dossier.py wraps them into a domain
error. The PDF export path (export_pdf) belongs to 05-05, not here.
"""

import shutil
from pathlib import Path

import win32com.client


def fill_and_recalc(
    template: Path,
    staging: Path,
    writes: dict[str, dict[str, object]] | None = None,
    derived_refs: dict[str, list[str]] | None = None,
) -> dict:
    """Byte-copy template -> staging, write mapped cells, CalculateFull, save.

    writes is sheet -> ref -> value. A None value clears that mapped writable
    input (D-04). derived_refs is sheet -> list of ref; the post-recalc values
    of those cells are returned as results[sheet][ref]. The staging file keeps
    its .xlsm suffix so macros survive; the source template is never written.
    """
    template = Path(template)
    staging = Path(staging)
    if staging.exists():
        raise OSError(f"staging path already exists: {staging}")
    shutil.copy2(template, staging)

    writes = writes or {}
    derived_refs = derived_refs or {}

    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        # T-05-04 / STACK.md: never update external links on a KCS .xlsm.
        wb = excel.Workbooks.Open(str(staging), UpdateLinks=0)
        try:
            for sheet, cells in writes.items():
                ws = wb.Sheets(sheet)
                for ref, value in cells.items():
                    rng = ws.Range(ref)
                    if value is None:
                        rng.ClearContents()  # D-04: clear a stale writable input
                    else:
                        rng.Value = value
            excel.CalculateFull()  # D-02: full recalc, not per-cell.
            results: dict = {}
            for sheet, refs in derived_refs.items():
                ws = wb.Sheets(sheet)
                results[sheet] = {ref: ws.Range(ref).Value for ref in refs}
            wb.Save()  # stays .xlsm (macros preserved)
        finally:
            wb.Close(SaveChanges=False)
        return results
    finally:
        excel.Quit()
