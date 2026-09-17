"""DOC-04..DOC-07 controlled culvert output workbooks.

openpyxl is safe ONLY for a NEW `.xlsx`. The KCS `.xlsm` templates keep the
Excel COM route (`office.fill_and_recalc` / `office.export_pdf`) because a
`Workbook.save` there would destroy macros, ActiveX, OLE and printer settings
(CLAUDE.md "Host vs core"). This module therefore never opens anything under
`templates/`, and never rewrites a source or an existing output: a `.xlsm`
suffix and an existing path are refused, and the out path must resolve under the
run directory (T-12-01/T-12-06).

Only the layout is written here — the print area, A3 landscape, the repeating
title rows and the DRAFT page header. Every number is projected from a persisted
core artefact; the writer recomputes nothing and holds no second numeric path.
The PDF half uses `office.export_pdf` and nothing else: the host converts, the
workbook already carries the layout (DOC-06, D-12).
"""

import json
import re
import unicodedata
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

from kcs_core import office, pdfimg
from kcs_core.dossier import _write_json_atomic
from kcs_core.run import sha256_file, verify_sources

#: D-16: the in-workbook marker. It rides row 1 of every sheet (inside
#: print_title_rows, so it repeats on paper) AND the page header (oddHeader), so
#: a host that drops one still prints the other (RESEARCH A1).
_BANNER = ["DRAFT — còn dòng chưa giải; không phải bản đã duyệt (D-16)"]

#: D-10: the workbook opens with a summary, then the reconciliation.
_TONG_HOP_HEADERS = [
    "Vật liệu",
    "ĐVT",
    "Phạm vi",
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

#: D-10/D-11: the component detail behind the reconciliation — one line per
#: scope member, with the formula and the rollup state the takeoff printed.
_CHI_TIET_HEADERS = [
    "Mã dòng",
    "Mã nhóm",
    "Cấu kiện",
    "Vật liệu",
    "ĐVT",
    "Phạm vi",
    "Thành viên",
    "Công thức",
    "Giá trị bóc tách",
    "Quy tắc",
    "Trạng thái",
]

#: D-11: the appendix a printed row is checked against — formula, operands,
#: unit, rules and file/page/region/cell, in the SAME workbook/PDF as the row.
_PHU_LUC_HEADERS = [
    "Mã dòng",
    "Bên",
    "Công thức",
    "Toán hạng",
    "ĐVT",
    "Quy tắc",
    "Mã bằng chứng",
    "Tệp / sheet",
    "Trang",
    "Vùng",
    "Ô",
    "sha256 nguồn",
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

#: DOC-05/D-09: the second workbook is purchase/order material ONLY. No column
#: is labelled BVTC or bóc tách: an order quantity never stands in a design or
#: measured column (D-05, T-12-03).
_VAT_TU_HEADERS = [
    "Mã quy tắc",
    "Vật liệu",
    "Quy cách",
    "ĐVT",
    "Cơ sở (đã duyệt)",
    "Giá trị nguồn",
    "Hao hụt (%)",
    "Khối lượng gộp",
    "Chiều dài thương phẩm",
    "Đơn vị thương phẩm",
    "Bước làm tròn",
    "Quy tắc làm tròn",
    "Số mua (đề xuất)",
    "Dư do làm tròn",
    "Cấu kiện đóng góp",
    "Trạng thái",
    "Chưa giải",
]

_VAT_TU_PHU_LUC_HEADERS = [
    "Mã quy tắc",
    "Bước",
    "Công thức",
    "Toán hạng",
    "ĐVT",
    "Quy tắc / căn cứ",
    "Nguồn",
]

_VAT_TU_CHUA_GIAI_HEADERS = [
    "Mã quy tắc",
    "Vật liệu",
    "Quy cách",
    "ĐVT",
    "Cơ sở",
    "Trạng thái",
    "Lý do chưa giải",
]

#: A staged workbook is DRAFT-named or OFFICIAL-named; one file carries one kind.
_TARGET_KINDS = ("quantity", "purchase")
_STAGING_PARTS = ("culvert", "output", "staging")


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


def _fold(value) -> str:
    """Accent-folded lowercase text: the ASCII fallback a host PDF may carry
    (RESEARCH A2). Never an assertion that a tolerance exists — a comparison
    against both forms."""
    return (
        unicodedata.normalize("NFKD", str(value))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )


def _rect_text(rect):
    """A page-region locator as one printable cell (D-11)."""
    if not rect:
        return None
    try:
        return "(" + ", ".join(f"{float(v):.2f}" for v in rect) + ")"
    except (TypeError, ValueError):
        return str(rect)


def _rule_text(takeoff: dict) -> str:
    """The rules a takeoff side names, folded into one cell (D-11)."""
    refs = takeoff.get("rule_refs") or {}
    for key in ("member_formulas", "roles", "rules"):
        values = refs.get(key) if isinstance(refs, dict) else None
        if values:
            return ", ".join(sorted(str(v) for v in values))
    return ""


def _load_json(path):
    path = Path(path)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _load_rows(run_dir: Path) -> dict:
    path = run_dir / "culvert" / "reconcile" / "rows.json"
    if not path.exists():
        raise OutputError(
            [
                "no culvert reconcile rows: propose them first "
                "(kcs culvert --reconcile-propose; REC-01, D-01)"
            ]
        )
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


def _fit_columns(ws, max_width: int = 26) -> None:
    """Widen each column to what it actually holds, capped.

    D-11 asks for a main row whose reference code and locator can be checked ON
    PAPER; at the default width Excel clips a code against its non-empty
    neighbour, so the printed row could not be traced back to the appendix.
    The cap keeps the sheet printable on one A3 page width (D-12: never shrink
    the type to fit)."""
    for column in ws.iter_cols():
        letter = get_column_letter(column[0].column)
        longest = max(
            (len(str(cell.value)) for cell in column if cell.value is not None),
            default=0,
        )
        ws.column_dimensions[letter].width = max(10, min(longest + 2, max_width))


def _append(ws, table: list[list]) -> None:
    for line in table:
        ws.append(line)
    last_col = get_column_letter(max(ws.max_column, 1))
    ws.print_area = f"A1:{last_col}{max(ws.max_row, 1)}"
    _fit_columns(ws)


def _fill_tong_hop(rows: list[dict]) -> list[list]:
    """D-10: the summary leads — scope, status and a total per material — and an
    incomplete total says so and points at Chưa giải instead of looking whole."""
    buckets: dict[tuple, dict] = {}
    for row in rows:
        key = (str(row.get("material") or ""), str(row.get("unit") or ""))
        bucket = buckets.setdefault(
            key, {"count": 0, "unresolved": 0, "total": Decimal(0), "scopes": set()}
        )
        bucket["count"] += 1
        bucket["scopes"].update(
            str(s) for s in (row.get("scope") or {}).get("scope_ids") or []
        )
        bucket["scopes"].update(
            str(m.get("scope_id") or "") for m in row.get("members") or []
        )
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
                ", ".join(sorted(s for s in bucket["scopes"] if s)),
                bucket["count"],
                bucket["unresolved"],
                float(str(bucket["total"])) if complete else None,
                "đầy đủ" if complete else "còn dòng chưa giải",
                "" if complete else "Tổng chưa đầy đủ: xem sheet Chưa giải (D-10)",
            ]
        )
    return out


def _fill_doi_chieu(rows: list[dict]) -> list[list]:
    """D-03/D-12: BVTC, bóc tách, điều chỉnh and chênh lệch stay on ONE row, and
    a blocked row is listed like any other — it is never dropped to make the
    summary look complete (D-10, D-16)."""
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


def _fill_chi_tiet(rows: list[dict]) -> list[list]:
    """D-10: the component detail behind the reconciliation — one line per scope
    member of a D-02 group, one line per line row, each with its formula."""
    out = []
    for row in rows:
        takeoff = row.get("takeoff") or {}
        scope = ", ".join((row.get("scope") or {}).get("scope_ids") or [])
        head = [
            row.get("row_id"),
            row.get("group_id"),
            row.get("component"),
            row.get("material"),
            row.get("unit"),
            scope,
        ]
        members = row.get("members") or []
        if members:
            for member in members:
                out.append(
                    head
                    + [
                        member.get("scope_id"),
                        member.get("formula"),
                        _cell(member.get("qty_native")),
                        f"rollup: {member.get('rollup') or ''}",
                        member.get("status"),
                    ]
                )
            continue
        out.append(
            head
            + [
                takeoff.get("scope_id"),
                takeoff.get("formula"),
                _cell(takeoff.get("value")),
                _rule_text(takeoff),
                row.get("status"),
            ]
        )
    return out


def _fill_phu_luc(rows: list[dict]) -> list[list]:
    """D-11: one appendix line per side, carrying the formula, the operands, the
    unit, the rules and the file/page/region/cell a reader checks the printed
    number against. The audit JSON is not the only place the reasoning lives."""
    out = []
    for row in rows:
        bvtc = row.get("bvtc") or {}
        source = bvtc.get("source") or {}
        out.append(
            [
                row.get("row_id"),
                "BVTC",
                None,
                _cell(bvtc.get("value")),
                row.get("unit"),
                "nguồn đã gắn theo danh tính (D-01, D-11)",
                source.get("evidence_id"),
                source.get("sheet") or source.get("kind"),
                source.get("page"),
                _rect_text(source.get("rect")),
                source.get("address"),
                source.get("source_sha256"),
            ]
        )
        takeoff = row.get("takeoff") or {}
        members = row.get("members") or []
        operands = (
            ", ".join(str(m.get("scope_id") or "") for m in members)
            if members
            else (takeoff.get("scope_id") or "")
        )
        out.append(
            [
                row.get("row_id"),
                "Bóc tách",
                takeoff.get("formula"),
                operands,
                row.get("unit"),
                _rule_text(takeoff),
                takeoff.get("scope_id"),
                "takeoff/results.json",
                None,
                None,
                None,
                None,
            ]
        )
    return out


def _fill_chua_giai(rows: list[dict]) -> list[list]:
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


# ---------------------------------------------------------------------------
# the staged export set (Pitfall 8: selected by export id, never by mtime)
# ---------------------------------------------------------------------------


def _export_id_text(export_id) -> str:
    """A staging set name, never a path (T-12-06). Ids are minted by the op."""
    text = str(export_id or "").strip()
    if not text or text in {".", ".."} or any(c in text for c in "\\/:*?\"<>|"):
        raise OutputError(
            [
                f"export id {export_id!r} is not a staging set name; export ids "
                "are minted by kcs culvert --output-build and selected by id, "
                "never by newest-file mtime (Pitfall 8, T-12-06)"
            ]
        )
    return text


def staging_dir(run_dir, export_id) -> Path:
    """run/culvert/output/staging/<export_id>, through the run-artifact guard."""
    return pdfimg.require_run_artifact(
        Path(run_dir),
        Path(run_dir).joinpath(*_STAGING_PARTS) / _export_id_text(export_id),
    )


def record_export(run_dir, export_id, *, draft: bool, names: dict[str, str]) -> Path:
    """Record the staged set in `<staging>/export.json`: the export id, the draft
    flag and the sha256 of every file the set holds.

    A later call (the PDF export) ADDS to the recorded set instead of dropping
    what the workbook build recorded, so one export id always describes both the
    workbooks and their PDFs (DOC-06, DOC-09). Selection is by this id and these
    hashes — never by newest-file mtime (Pitfall 8)."""
    staging = staging_dir(run_dir, export_id)
    path = staging / "export.json"
    stored = _load_json(path) or {}
    kinds = {
        str(entry.get("name")): str(entry.get("kind"))
        for entry in stored.get("files") or []
    }
    kinds.update({str(name): str(kind) for name, kind in names.items()})
    files = [
        {"name": name, "kind": kinds[name], "sha256": sha256_file(staging / name)}
        for name in sorted(kinds)
        if (staging / name).is_file()
    ]
    _write_json_atomic(
        path, {"export_id": str(export_id), "draft": bool(draft), "files": files}
    )
    return path


def _refuse_target(run_dir: Path, out_path, draft: bool, kind: str) -> Path:
    """The D-09/T-12-01 refusal ladder, before any writer runs: the target must
    resolve under the run directory, must not be a `.xlsm` (the KCS template
    route is Excel COM), must not already exist, and a DRAFT workbook must SAY
    DRAFT in its name — the workbook carries the marker, and the name may not
    claim to be the approved artefact either (D-16)."""
    if kind not in _TARGET_KINDS:
        raise OutputError([f"unknown workbook kind {kind!r} (DOC-04, DOC-05)"])
    out_path = pdfimg.require_run_artifact(run_dir, Path(out_path))
    if out_path.suffix.lower() == ".xlsm":
        raise OutputError(
            [f"{kind} workbook must be .xlsx, not {out_path.suffix} (T-12-01)"]
        )
    if out_path.exists():
        raise OutputError([f"{kind} workbook already exists: {out_path} (D-09)"])
    if draft and "DRAFT" not in out_path.stem:
        raise OutputError(
            [
                f"refusing to write the DRAFT {kind} workbook to {out_path.name}: a "
                "draft says DRAFT in its name as well as in the workbook (D-16)"
            ]
        )
    return out_path


def _locked(run_dir: Path, kind: str) -> None:
    if verify_sources(run_dir) == "locked":
        raise OutputError(
            [f"run sources are locked; refusing to write a {kind} workbook (D-09)"]
        )


def _save(wb: Workbook, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    wb.close()
    return out_path


# ---------------------------------------------------------------------------
# DOC-04: the quantity + reconciliation workbook
# ---------------------------------------------------------------------------


def build_quantity_workbook(run_dir, out_path=None, *, draft=None) -> Path:
    """Build the DOC-04 quantity + reconciliation workbook and return its path.

    A NEW `.xlsx` only: an existing path, a `.xlsm` suffix and a source-locked
    run are refused (the `dossier.write_checking` ladder, T-12-01). When `draft`
    is true — or left to the caller's default of "any unresolved row" — every
    sheet carries the DRAFT page header, a repeating banner row, the DRAFT name
    and the Chưa giải sheet; the marker is IN the workbook, never filename-only
    (D-16). The sheets are the D-10/D-11 set: Tổng hợp, Đối chiếu, Chi tiết,
    Phụ lục, Chưa giải — and no blocked row is dropped to make a total look
    complete (D-10)."""
    run_dir = Path(run_dir)
    _locked(run_dir, "quantity")
    rows = _load_rows(run_dir)["rows"]
    if draft is None:
        draft = bool(_unresolved(rows))
    if out_path is None:
        out_path = run_dir / "culvert" / "output" / (
            "quantity-DRAFT.xlsx" if draft else "quantity.xlsx"
        )
    out_path = _refuse_target(run_dir, out_path, bool(draft), "quantity")

    wb = Workbook()
    _append(_sheet(wb, "Tổng hợp", _TONG_HOP_HEADERS, draft, first=True), _fill_tong_hop(rows))
    _append(_sheet(wb, "Đối chiếu", _DOI_CHIEU_HEADERS, draft, first=False), _fill_doi_chieu(rows))
    _append(_sheet(wb, "Chi tiết", _CHI_TIET_HEADERS, draft, first=False), _fill_chi_tiet(rows))
    _append(_sheet(wb, "Phụ lục", _PHU_LUC_HEADERS, draft, first=False), _fill_phu_luc(rows))
    _append(_sheet(wb, "Chưa giải", _CHUA_GIAI_HEADERS, draft, first=False), _fill_chua_giai(rows))
    return _save(wb, out_path)


# ---------------------------------------------------------------------------
# DOC-05: the purchase/order workbook
# ---------------------------------------------------------------------------


def purchase_path(run_dir) -> Path:
    """run/culvert/reconcile/purchase.json — the purchase artefact this writer
    COPIES. Nothing is recomputed here: compute_purchase is never called (D-09)."""
    return pdfimg.require_run_artifact(
        Path(run_dir), Path(run_dir) / "culvert" / "reconcile" / "purchase.json"
    )


def _fill_vat_tu(rows: list[dict]) -> list[list]:
    """DOC-05/D-06: the order rows, each with its ONE basis, the source value it
    starts from, the loss allowance, the commercial stock, the rounding and the
    residue — with every contributing reconcile row listed. A pending row keeps
    a JSON null quantity and names what is missing; the digit zero is never
    substituted (D-07, D-16)."""
    out = []
    for row in rows:
        out.append(
            [
                row.get("rule_id"),
                row.get("material"),
                row.get("spec"),
                row.get("unit"),
                row.get("basis"),
                _cell(row.get("base_qty")),
                _cell(row.get("waste_pct")),
                _cell(row.get("gross_qty")),
                _cell(row.get("stock_length")),
                row.get("stock_unit"),
                _cell(row.get("round_step")),
                row.get("round_mode"),
                _cell(row.get("purchase_qty")),
                _cell(row.get("remainder")),
                ", ".join(row.get("contributors") or []),
                row.get("status"),
                "; ".join(row.get("unresolved") or []),
            ]
        )
    return out


def _fill_vat_tu_phu_luc(rows: list[dict]) -> list[list]:
    """D-11 for the purchase book: the chain a printed order number is checked
    against — base, allowance, division, rounding — and the residue, which is
    arithmetic ONLY and never a cutting plan (D-08)."""
    out = []
    for row in rows:
        operands = (
            f"base={row.get('base_qty')}; waste_pct={row.get('waste_pct')}; "
            f"stock_length={row.get('stock_length')}; round_step={row.get('round_step')}"
        )
        out.append(
            [
                row.get("rule_id"),
                "cơ sở → hao hụt → thương phẩm → làm tròn",
                "gross = base + base * waste_pct / 100; "
                "purchase_qty = round(gross / stock_length) theo round_mode, "
                "bước round_step; dư = gross - purchase_qty * stock_length",
                operands,
                row.get("unit"),
                f"{row.get('round_mode')} (bảng quy tắc mua đã duyệt; D-07, D-08)",
                "run/culvert/reconcile/purchase.json",
            ]
        )
    return out


def _fill_vat_tu_chua_giai(rows: list[dict]) -> list[list]:
    out = []
    for row in rows:
        out.append(
            [
                row.get("rule_id"),
                row.get("material"),
                row.get("spec"),
                row.get("unit"),
                row.get("basis"),
                row.get("status"),
                "; ".join(row.get("unresolved") or []),
            ]
        )
    return out


def build_purchase_workbook(run_dir, out_path=None, *, draft=None) -> Path:
    """Build the DOC-05 purchase/order workbook and return its path.

    A COPIE of `run/culvert/reconcile/purchase.json`: the writer never calls
    `compute_purchase` and never computes an order quantity, so the workbook can
    never disagree with the persisted artefact. A missing purchase.json is an
    `OutputError` naming that artefact — there is no default table. Pending rows
    appear on `Chưa giải` with a JSON null quantity, never as a 0 (D-07, D-09).
    The same A3 layout and the same in-workbook DRAFT markers as the quantity
    book; the target refusals are identical (T-12-01)."""
    run_dir = Path(run_dir)
    _locked(run_dir, "purchase")
    path = purchase_path(run_dir)
    if not path.exists():
        raise OutputError(
            [
                "no culvert purchase quantities: compute them first "
                "(kcs culvert --purchase-compute); the purchase workbook copies "
                "run/culvert/reconcile/purchase.json and is never recomputed "
                "here (DOC-05, D-09)"
            ]
        )
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("rows") or []
    pending = payload.get("pending") or []
    if draft is None:
        draft = bool(pending)
    if out_path is None:
        out_path = run_dir / "culvert" / "output" / (
            "purchase-DRAFT.xlsx" if draft else "purchase.xlsx"
        )
    out_path = _refuse_target(run_dir, out_path, bool(draft), "purchase")

    wb = Workbook()
    _append(_sheet(wb, "Vật tư", _VAT_TU_HEADERS, draft, first=True), _fill_vat_tu(rows))
    _append(
        _sheet(wb, "Phụ lục", _VAT_TU_PHU_LUC_HEADERS, draft, first=False),
        _fill_vat_tu_phu_luc(rows),
    )
    _append(
        _sheet(wb, "Chưa giải", _VAT_TU_CHUA_GIAI_HEADERS, draft, first=False),
        _fill_vat_tu_chua_giai(pending),
    )
    return _save(wb, out_path)


# ---------------------------------------------------------------------------
# DOC-06/DOC-07: PDF export and content check
# ---------------------------------------------------------------------------


def visible_sheets(xlsx_path) -> list[str]:
    """The print group is the workbook's own sheet order, so the PDF carries the
    same sheets in the same order as the file a reader opens (DOC-06, D-09)."""
    wb = load_workbook(str(xlsx_path))
    try:
        return [
            ws.title for ws in wb.worksheets if getattr(ws, "sheet_state", "visible") == "visible"
        ]
    finally:
        wb.close()


def export_workbooks_pdf(run_dir, export_id) -> list[dict]:
    """Convert every staged workbook of ONE export id to PDF (DOC-06, D-09).

    The host does the converting through `office.export_pdf` only (SaveAs
    FileFormat 57, the one working host API in this environment) — the layout,
    the print areas and the DRAFT markers are already ON the workbook, so
    nothing is re-imposed here and office.py is not touched. A pdf that already
    exists is refused: an export never overwrites (T-12-01). The recorded set is
    extended with the PDF hashes so one export id describes all four files."""
    run_dir = Path(run_dir)
    staging = staging_dir(run_dir, export_id)
    manifest = _load_json(staging / "export.json") or {}
    staged = [
        entry
        for entry in manifest.get("files") or []
        if str(entry.get("kind")) in _TARGET_KINDS
    ]
    if not staged:
        raise OutputError(
            [
                f"export {export_id} holds no staged workbook: build the set first "
                "(kcs culvert --output-build) — staging is selected by export id, "
                "never by newest-file mtime (Pitfall 8, DOC-06)"
            ]
        )
    converted = []
    for entry in staged:
        source = staging / str(entry.get("name"))
        if source.suffix.lower() != ".xlsx":
            raise OutputError(
                [
                    f"staged export {source.name!r} is not a .xlsx: this exporter "
                    "converts only the NEW output workbooks, never a KCS template "
                    "(T-12-01, DOC-06)"
                ]
            )
        pdf = source.with_suffix(".pdf")
        if pdf.exists():
            raise OutputError(
                [f"pdf already exists: {pdf}; an export is never overwritten (D-09)"]
            )
        office.export_pdf(source, pdf, print_sheets=visible_sheets(source))
        converted.append(
            {"kind": str(entry.get("kind")), "xlsx": str(source), "pdf": str(pdf)}
        )
    record_export(
        run_dir,
        export_id,
        draft=bool(manifest.get("draft")),
        names={Path(item["pdf"]).name: f"{item['kind']}-pdf" for item in converted},
    )
    return converted


def _pdf_text(pdf_path) -> tuple[str, str]:
    """The PDF's text and its accent-folded form (RESEARCH A2: assert key
    strings, never a raster diff and never a page count)."""
    import pymupdf

    doc = pymupdf.open(str(pdf_path))
    try:
        text = "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()
    return text, _fold(text)


def _in_text(text: str, folded: str, needle) -> bool:
    """A token counts as present when it is there as written or ASCII-folded —
    the host may fold accents when it emits the page (RESEARCH A2)."""
    needle = str(needle or "")
    if not needle:
        return True
    if needle in text or needle.lower() in text.lower():
        return True
    return _fold(needle) in folded


def _is_token(value) -> bool:
    """An identifier a printed page can be checked against: a row/scope/message
    code. Vietnamese prose always carries a space, so a sentence is never a
    token (DOC-06)."""
    text = value.strip()
    return (
        4 <= len(text) <= 64
        and text.isascii()
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+!:/=-]*", text) is not None
    )


def content_check(xlsx_path, pdf_path) -> dict:
    """Check that the PDF is the printed form of THIS workbook (DOC-06, DOC-07).

    Three things must hold: a draft workbook's PDF carries the DRAFT marker, a
    workbook with unresolved rows carries a Chưa giải marker, and the PDF text
    carries at least one identity/material token the workbook itself holds. A
    missing PDF, a silent host drop or an unreadable pair raises `OutputError`
    with every reason — a skipped host is never a pass."""
    xlsx_path = Path(xlsx_path)
    pdf_path = Path(pdf_path)
    errors: list[str] = []
    if not xlsx_path.is_file():
        errors.append(f"no workbook to check: {xlsx_path} (DOC-06)")
    if not pdf_path.is_file():
        errors.append(f"no pdf to check: {pdf_path} (DOC-06)")
    if errors:
        raise OutputError(errors)

    wb = load_workbook(str(xlsx_path))
    try:
        draft = any(
            "DRAFT" in (wb[name].oddHeader.center.text or "") for name in wb.sheetnames
        )
        header_row = 2 if draft else 1
        tokens: list[str] = []
        data_rows = 0
        for name in wb.sheetnames:
            for row in wb[name].iter_rows(min_row=header_row + 1, values_only=True):
                if not [c for c in row if c not in (None, "")]:
                    continue
                data_rows += 1
                tokens.extend(
                    c.strip() for c in row if isinstance(c, str) and _is_token(c)
                )
        unresolved = False
        if "Chưa giải" in wb.sheetnames:
            unresolved = any(
                [cell for cell in row if cell not in (None, "")]
                for row in wb["Chưa giải"].iter_rows(
                    min_row=header_row + 1, values_only=True
                )
            )
    finally:
        wb.close()

    text, folded = _pdf_text(pdf_path)
    if draft and not _in_text(text, folded, "DRAFT"):
        errors.append(
            f"the pdf carries no DRAFT marker although every sheet of "
            f"{xlsx_path.name} is a draft — DRAFT lives in the workbook, never in "
            "the filename alone (DOC-07, D-16)"
        )
    if unresolved and not _in_text(text, folded, "Chưa giải"):
        errors.append(
            f"the workbook lists unresolved rows but the pdf carries no Chưa giải "
            f"marker: {pdf_path.name} would read as a complete set (DOC-06, D-10)"
        )
    found = [token for token in tokens if _in_text(text, folded, token)]
    if data_rows and not found:
        errors.append(
            "the pdf text carries none of the workbook's identity/material tokens "
            f"({', '.join(sorted(set(tokens))[:3]) or 'no token at all'}) — the pdf "
            f"is not the printed form of {xlsx_path.name} (DOC-06)"
        )
    if errors:
        raise OutputError(errors)
    return {
        "draft": draft,
        "unresolved": unresolved,
        "tokens": sorted(set(found)),
        "chars": len(text),
    }
