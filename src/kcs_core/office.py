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


def inspect_print_layout(staged_xlsm: Path, sheets: list[str]) -> list[dict]:
    """Read each print-set sheet's print area, page setting, and blankness (D-11).

    sheets is the template macro print list (D-10), not worksheet tab order.
    Opens with UpdateLinks=0 (T-05-04) and never saves. page_count is
    HPageBreaks.Count + 1 when a print area is set, else 0 (a missing/empty
    print area blocks export, D-12). blank is True when UsedRange is missing or
    is a single empty cell. This is the host boundary: OSError/RuntimeError on
    COM failure; no domain rules here."""
    staged_xlsm = Path(staged_xlsm)
    sheets = list(sheets or [])
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Open(str(staged_xlsm), UpdateLinks=0)
        try:
            layout: list[dict] = []
            for name in sheets:
                ws = wb.Sheets(name)
                print_area = None
                area = ws.PageSetup.PrintArea
                if area:
                    print_area = str(area)
                page_count = (int(ws.HPageBreaks.Count) + 1) if print_area else 0
                paper = int(ws.PageSetup.PaperSize)
                orientation = int(ws.PageSetup.Orientation)
                layout.append(
                    {
                        "name": name,
                        "print_area": print_area,
                        "page_count": page_count,
                        "paper": paper,
                        "orientation": orientation,
                        "blank": _sheet_blank(ws),
                    }
                )
            return layout
        finally:
            wb.Close(SaveChanges=False)
    finally:
        excel.Quit()


def _sheet_blank(ws) -> bool:
    """True when the sheet has no used range, or a single empty cell (D-12)."""
    try:
        used = ws.UsedRange
        if used is None:
            return True
        if int(used.Count) == 1:
            val = used.Value
            return val is None or (isinstance(val, str) and not val.strip())
        return False
    except Exception:
        return True
