"""DOC-04..DOC-07 controlled culvert output workbooks.

openpyxl is safe ONLY for a NEW `.xlsx`. The KCS `.xlsm` templates keep the
Excel COM route (`office.fill_and_recalc` / `office.export_pdf`) because a
`Workbook.save` there would destroy macros, ActiveX, OLE and printer settings
(CLAUDE.md "Host vs core"). This module therefore never opens anything under
`templates/`, never calls Excel COM, and never rewrites a source or an existing
output: a `.xlsm` suffix and an existing path are refused, and the out path must
resolve under the run directory (T-12-01/T-12-06).

Only the layout is written here — the print area, A3 landscape, the repeating
title rows and the DRAFT page header. Every number is projected from a persisted
core artefact; the writer recomputes nothing and holds no second numeric path.
"""

from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from kcs_core import pdfimg
from kcs_core.run import verify_sources

#: D-16: the in-workbook marker. It rides row 1 of every sheet (inside
#: print_title_rows, so it repeats on paper) AND the page header (oddHeader), so
#: a host that drops one still prints the other (RESEARCH A1).
_BANNER = ["DRAFT — còn dòng chưa giải; không phải bản đã duyệt (D-16)"]

#: D-10: the workbook opens with a summary, then the reconciliation.
_TONG_HOP_HEADERS = [
    "Vật liệu",
    "ĐVT",
    "Số dòng",
    "Số dòng chưa giải",
    "Tổng bóc tách (đã duyệt)",
    "Trạng thái",
    "Ghi chú",
]

#: D-03/D-16: BVTC and bóc tách are the two sides as recorded; the adjustment
#: column is a separate, decided value. The labels say which is which.
_DOI_CHIEU_HEADERS = [
    "Mã dòng",
    "Mã nhóm",
    "Cấu kiện",
    "Vật liệu",
    "ĐVT",
    "Phạm vi",
    "BVTC (đề xuất)",
    "Bóc tách (đề xuất)",
    "Chênh lệch",
    "Điều chỉnh (đã duyệt)",
    "Sau điều chỉnh (đã duyệt)",
    "Trạng thái",
    "Chưa giải",
    "Mã tham chiếu",
    "Nguồn ngắn",
]

_CHUA_GIAI_HEADERS = [
    "Mã dòng",
    "Mã nhóm",
    "Cấu kiện",
    "Vật liệu",
    "ĐVT",
    "Trạng thái",
    "Lý do chưa giải",
    "Nguồn",
]


class OutputError(Exception):
    """Every problem of one call, collected — never a partial write (V5)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


def _cell(value):
    """A persisted Decimal string reaches an openpyxl cell as a float ONLY here.

    A missing value stays None — a missing row/scope is never a 0 (D-16)."""
    if value is None:
        return None
    return float(str(Decimal(str(value))))


def _load_rows(run_dir: Path) -> dict:
    path = run_dir / "culvert" / "reconcile" / "rows.json"
    if not path.exists():
        raise OutputError(
            [
                "no culvert reconcile rows: propose them first "
                "(kcs culvert --reconcile-propose; REC-01, D-01)"
            ]
        )
    import json

    return json.loads(path.read_text(encoding="utf-8"))


def _unresolved(rows: list[dict]) -> list[dict]:
    """Every row that is not `ok`, in persisted order — the Chưa giải subject."""
    return [row for row in rows if str(row.get("status") or "") != "ok"]


def _source_line(row: dict) -> str:
    """D-11: a short source on the main line — the workbook cell and the takeoff
    scope, so a printed row can be traced without the audit JSON."""
    side = row.get("bvtc") or {}
    source = side.get("source") or {}
    bvtc = (
        f"{source.get('sheet')}!{source.get('address')}"
        if source.get("sheet")
        else (source.get("evidence_id") or "no BVTC reading")
    )
    takeoff = row.get("takeoff") or {}
    return f"{bvtc} / {takeoff.get('scope_id') or 'no takeoff line'}"


def _sheet(wb: Workbook, title: str, headers: list[str], draft: bool, first: bool):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    if draft:
        ws.append(list(_BANNER))
        ws.oddHeader.center.text = "DRAFT"
    ws.append(list(headers))
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = 8  # A3 (D-12)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0  # never squeeze the table onto one page (D-12)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:2" if draft else "1:1"
    last_col = get_column_letter(max(ws.max_column, 1))
    ws.print_area = f"A1:{last_col}{max(ws.max_row, 1)}"
    return ws


def _fill_tong_hop(rows: list[dict], draft: bool):
    """D-10: the summary leads — scope, status and a total per material — and an
    incomplete total says so and points at Chưa giải instead of looking whole."""
    buckets: dict[tuple, dict] = {}
    for row in rows:
        key = (str(row.get("material") or ""), str(row.get("unit") or ""))
        bucket = buckets.setdefault(key, {"count": 0, "unresolved": 0, "total": Decimal(0)})
        bucket["count"] += 1
        if str(row.get("status") or "") != "ok":
            bucket["unresolved"] += 1
            continue
        value = (row.get("takeoff") or {}).get("value")
        if value is not None:
            bucket["total"] += Decimal(str(value))
    out = []
    for (material, unit), bucket in sorted(buckets.items()):
        complete = bucket["unresolved"] == 0
        out.append(
            [
                material,
                unit,
                bucket["count"],
                bucket["unresolved"],
                float(str(bucket["total"])) if complete else None,
                "đầy đủ" if complete else "còn dòng chưa giải",
                "" if complete else "Tổng chưa đầy đủ: xem sheet Chưa giải (D-10)",
            ]
        )
    return out


def _fill_doi_chieu(rows: list[dict]):
    out = []
    for row in rows:
        adjustment = row.get("adjustment") or {}
        out.append(
            [
                row.get("row_id"),
                row.get("group_id"),
                row.get("component"),
                row.get("material"),
                row.get("unit"),
                ", ".join((row.get("scope") or {}).get("scope_ids") or []),
                _cell((row.get("bvtc") or {}).get("value")),
                _cell((row.get("takeoff") or {}).get("value")),
                _cell(row.get("difference")),
                _cell(adjustment.get("value")),
                _cell(row.get("after_adjustment")),
                row.get("status"),
                "; ".join(row.get("unresolved") or []),
                row.get("row_id"),
                _source_line(row),
            ]
        )
    return out


def _fill_chua_giai(rows: list[dict]):
    out = []
    for row in _unresolved(rows):
        out.append(
            [
                row.get("row_id"),
                row.get("group_id"),
                row.get("component"),
                row.get("material"),
                row.get("unit"),
                row.get("status"),
                "; ".join(row.get("unresolved") or []),
                _source_line(row),
            ]
        )
    return out


def _append(ws, table: list[list]) -> None:
    for line in table:
        ws.append(line)
    last_col = get_column_letter(max(ws.max_column, 1))
    ws.print_area = f"A1:{last_col}{max(ws.max_row, 1)}"


def build_quantity_workbook(run_dir, out_path=None, *, draft=None) -> Path:
    """Build the DOC-04 quantity + reconciliation workbook and return its path.

    A NEW `.xlsx` only: an existing path, a `.xlsm` suffix and a source-locked
    run are refused (the `dossier.write_checking` ladder, T-12-01). When `draft`
    is true — or left to the caller's default of "any unresolved row" — every
    sheet carries the DRAFT page header, a repeating banner row and the Chưa
    giải sheet; the filename stem says DRAFT in ADDITION, never instead (D-16).
    """
    run_dir = Path(run_dir)
    if verify_sources(run_dir) == "locked":
        raise OutputError(
            ["run sources are locked; refusing to write a quantity workbook (D-09)"]
        )
    rows = _load_rows(run_dir)["rows"]
    if draft is None:
        draft = bool(_unresolved(rows))
    if out_path is None:
        name = "quantity-DRAFT.xlsx" if draft else "quantity.xlsx"
        out_path = run_dir / "culvert" / "output" / name
    out_path = pdfimg.require_run_artifact(run_dir, Path(out_path))
    if out_path.suffix.lower() == ".xlsm":
        raise OutputError(
            [f"quantity workbook must be .xlsx, not {out_path.suffix} (T-12-01)"]
        )
    if out_path.exists():
        raise OutputError([f"quantity workbook already exists: {out_path} (D-09)"])

    wb = Workbook()
    tong_hop = _sheet(wb, "Tổng hợp", _TONG_HOP_HEADERS, draft, first=True)
    doi_chieu = _sheet(wb, "Đối chiếu", _DOI_CHIEU_HEADERS, draft, first=False)
    chua_giai = _sheet(wb, "Chưa giải", _CHUA_GIAI_HEADERS, draft, first=False)
    _append(tong_hop, _fill_tong_hop(rows, draft))
    _append(doi_chieu, _fill_doi_chieu(rows))
    _append(chua_giai, _fill_chua_giai(rows))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    wb.close()
    return out_path
