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
import shutil
import unicodedata
from decimal import Decimal, InvalidOperation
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


def _staging_path(run_dir, export_id) -> Path:
    """run/culvert/output/staging/<export_id> — the READ path.

    `staging_dir` additionally re-hashes every recorded source
    (`pdfimg.require_run_artifact`). The audit builder reads a staged set without
    touching run.json, so the read path joins and validates the id instead
    (T-12-06)."""
    return Path(run_dir).joinpath(*_STAGING_PARTS) / _export_id_text(export_id)


def staging_dir(run_dir, export_id) -> Path:
    """run/culvert/output/staging/<export_id>, through the run-artifact guard."""
    return pdfimg.require_run_artifact(
        Path(run_dir), _staging_path(run_dir, export_id)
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


# ---------------------------------------------------------------------------
# D-14/D-15 step 2: the whole-set OFFICIAL release
# ---------------------------------------------------------------------------

#: The four staged files one export id must hold before the set can be released:
#: a workbook and ITS OWN pdf, twice (D-09, D-14).
_RELEASE_KINDS = ("quantity", "purchase", "quantity-pdf", "purchase-pdf")

#: The accepted set's own two sidecars, written last by `promote_set` (D-14).
_ACCEPTED_AUDIT = "audit.json"
_ACCEPTED_MANIFEST = "export.json"


def export_manifest(run_dir, export_id) -> dict:
    """The recorded set of ONE export id, or {} when nothing was recorded.

    Selected by the id the build wrote into `export.json` — never by newest-file
    mtime (Pitfall 8, T-12-06)."""
    manifest = _load_json(_staging_path(run_dir, export_id) / "export.json")
    if not isinstance(manifest, dict):
        return {}
    if str(manifest.get("export_id") or "") != _export_id_text(export_id):
        return {}
    return manifest


def staged_entries(run_dir, export_id) -> list[dict]:
    """Every staged file of one export id, re-hashed against what the export
    recorded (the `dossier.promote_pair` discipline).

    A missing, empty or changed staged file refuses the WHOLE set before anything
    is copied: a failed member never rides into an accepted set, and a staged set
    is never read by clock time (T-12-01, D-14, Pitfall 8)."""
    manifest = export_manifest(run_dir, export_id)
    if not manifest:
        raise OutputError(
            [
                f"no recorded export set {export_id!r}: build and export it first "
                "(kcs culvert --output-build --output-export); a set is selected by "
                "its recorded id, never by newest-file mtime (Pitfall 8, DOC-06)"
            ]
        )
    staging = _staging_path(run_dir, export_id)
    entries = []
    for entry in manifest.get("files") or []:
        name = str(entry.get("name") or "")
        path = staging / name
        if not path.is_file() or path.stat().st_size == 0:
            raise OutputError(
                [f"staged {name!r} is missing or empty: the whole set is refused (T-12-01, D-14)"]
            )
        digest = sha256_file(path)
        if digest != str(entry.get("sha256") or ""):
            raise OutputError(
                [
                    f"staged {name!r} changed since export (recorded "
                    f"{entry.get('sha256')}, current {digest}); refusing to promote "
                    "any part of the set (T-12-01, D-14)"
                ]
            )
        entries.append(
            {
                "name": name,
                "kind": str(entry.get("kind") or ""),
                "sha256": digest,
                "path": path,
            }
        )
    return sorted(entries, key=lambda item: item["name"])


def release_payload(export_id, manifest) -> dict:
    """The D-15 step-2 decision payload: ONE export id and the sha256 the export
    recorded for every file of that set.

    The exact bytes of the staged set — never a filename, never a page count and
    never a purchase quantity. Re-exporting a member rewrites the manifest and so
    produces a DIFFERENT payload: a release decision never inherits content it did
    not see (D-15)."""
    return {
        "export_id": _export_id_text(export_id),
        "files": [
            {"name": str(entry.get("name") or ""), "sha256": str(entry.get("sha256") or "")}
            for entry in sorted(
                manifest.get("files") or [], key=lambda entry: str(entry.get("name") or "")
            )
        ],
    }


def release_token_current(run_dir, payload) -> bool:
    """True when an approved `culvert_release` row still hashes THIS payload.

    A `culvert_reference` row is a different gate, keyed elsewhere in the audit:
    a closed reference set is step 1 of D-15 and never satisfies this lookup
    (Pitfall 7)."""
    from kcs_core.profile import token_valid

    return any(
        isinstance(row, dict)
        and row.get("gate") == "culvert_release"
        and token_valid(row, payload)
        for row in _load_json(Path(run_dir) / "approvals.json") or []
    )


def released_export_id(run_dir) -> str | None:
    """The export id the LAST approved `culvert_release` decision names, or None.

    The accepted set is located by the decision's own payload, never by the
    newest file on disk (Pitfall 8)."""
    for row in reversed(_load_json(Path(run_dir) / "approvals.json") or []):
        if (
            isinstance(row, dict)
            and row.get("gate") == "culvert_release"
            and row.get("approved") is True
        ):
            export_id = str((row.get("canonical_payload") or {}).get("export_id") or "")
            if export_id:
                return export_id
    return None


def accepted_sets(run_dir, export_id) -> list[Path]:
    """Every accepted set of one export id, base first then -2, -3 … — the order
    `promote_set` made them in, never a clock time (Pitfall 8)."""
    out_dir = Path(run_dir) / "culvert" / "output"
    base = _export_id_text(export_id)
    sets = [out_dir / base]
    n = 2
    while (out_dir / f"{base}-{n}").is_dir():
        sets.append(out_dir / f"{base}-{n}")
        n += 1
    return [path for path in sets if path.is_dir()]


def accepted_set(run_dir, export_id) -> Path | None:
    """The current accepted set of one export id (the last one promoted), or None."""
    sets = accepted_sets(run_dir, export_id)
    return sets[-1] if sets else None


def _unique_set_dir(run_dir, export_id) -> Path:
    """The never-overwritten accepted location for one export id: the base name,
    else -2, -3 … for the WHOLE set, so no member of an already released set can
    be collided with (the `dossier._unique_stem_paths` rule, D-14)."""
    out_dir = Path(run_dir) / "culvert" / "output" / _export_id_text(export_id)
    candidate, n = out_dir, 2
    while candidate.exists():
        candidate = out_dir.parent / f"{out_dir.name}-{n}"
        n += 1
    return candidate


def reference_blockers(run_dir) -> list[str]:
    """Why the step-1 reference set does not license a release (D-13, D-15).

    One home for the two reference conditions, shared by the release op and the
    audit's culvert domain: a set that is not closed, and a set whose
    `culvert_reference` approval no longer hashes what is on disk, are the same
    refusal."""
    from kcs_core.audit import _reference_token_current

    reference = _load_json(Path(run_dir) / "culvert" / "reference.json")
    if not isinstance(reference, dict) or reference.get("status") != "closed":
        return ["culvert: reference set is not closed (REC-03, D-13)"]
    if not _reference_token_current(run_dir, reference):
        return [
            "culvert: reference set is closed but its culvert_reference approval "
            "is not current (D-15 step 1)"
        ]
    return []


def _purchase_unsettled(purchase: dict, current_table: dict | None) -> list[str]:
    """Why a PRESENT purchase table is unsettled (DOC-07, D-08, D-16).

    One home for the pending set `build_purchase_workbook` already lists on Chưa
    giải, shared by `draft_blockers` and `official_blockers` so the two cannot
    drift: a file-level status other than `ok` (missing or empty counts), every
    row OR pending entry whose status is not `ok`, and — when `current_table`
    is the approved purchase rule table — every persisted `ok` row whose
    `PURCHASE_DECISION_FIELDS` no longer agree with the rule that is approved
    NOW. `compute_purchase` records the no-approved-rule sentinel in `pending`
    only — `rows` stays empty when there is no ok demand — so a rows-only walk
    lets an unsettled table build a non-DRAFT set and promote the whole set
    OFFICIAL. Re-approving a corrected rule does not rewrite purchase.json, so
    the field comparison against the current table is the only thing that can
    see a superseded order number (D-08).

    "Empty" in that compare means None or the empty text, NEVER falsy: the
    approved table is the caller's JSON as given, so `waste_pct` may be the
    NUMBER 0 (CLI `--rules` json.loads, MCP `list[dict]`) while
    `compute_purchase` persists `str(Decimal(0))` -> `"0"`. A legal explicit 0 %
    is a current decision (D-07 forbids defaulting a MISSING waste to 0 %, not
    recording one) and must not be read as a superseded table, or the set could
    never leave DRAFT and the recompute the reason names could never clear it.
    Two present texts also agree when both parse to the same Decimal, so `0.0`
    matches `"0"` and a numeric field is never compared as digits only."""
    reasons: list[str] = []
    status = str(purchase.get("status") or "")
    if status != "ok":
        reasons.append(
            "purchase table status is "
            + (status or "missing")
            + ": unsettled purchase quantities keep the set DRAFT and out of "
            "OFFICIAL (DOC-07, D-08, D-16)"
        )
    for row in list(purchase.get("rows") or []) + list(purchase.get("pending") or []):
        if not isinstance(row, dict) or str(row.get("status") or "") == "ok":
            continue
        reasons.append(
            "purchase group "
            + str(row.get("rule_id") or row.get("material") or "(unnamed)")
            + " is pending: "
            + ("; ".join(row.get("unresolved") or []) or "no reason recorded")
            + " — one settled group never licenses the whole table (D-08)"
        )
    if isinstance(current_table, dict):
        from kcs_core.culvert_reconcile import PURCHASE_DECISION_FIELDS

        def _agrees(persisted, current) -> bool:
            """D-07/D-08: only None is empty. Two present texts agree when they are
            equal, or when both construct the same Decimal (so a JSON `0` / `0.0`
            matches the persisted `"0"` while `"10"` vs `"0"` does not). A text
            Decimal cannot parse is simply not numerically equal — never an
            error, never a default."""
            left = "" if persisted is None else str(persisted)
            right = "" if current is None else str(current)
            if left == right:
                return True
            try:
                return Decimal(left) == Decimal(right)
            except InvalidOperation:
                return False

        rules = {
            str(rule.get("rule_id") or ""): rule
            for rule in current_table.get("rules") or []
            if isinstance(rule, dict)
        }
        for row in purchase.get("rows") or []:
            if not isinstance(row, dict) or str(row.get("status") or "") != "ok":
                continue
            rule = rules.get(str(row.get("rule_id") or ""))
            if rule is not None and all(
                _agrees(row.get(field), rule.get(field))
                for field in PURCHASE_DECISION_FIELDS
            ):
                continue
            reasons.append(
                "purchase group "
                + str(row.get("rule_id") or row.get("material") or "(unnamed)")
                + " was computed under a different purchase rule table than the one "
                "now approved: recompute it with kcs culvert --purchase-compute "
                "before this set can leave DRAFT (DOC-05, D-07, D-08)"
            )
    return reasons


def draft_blockers(run_dir) -> list[str]:
    """Why the workbook set is a DRAFT (DOC-07, D-16).

    Draft is unresolved quantities, an unclosed/stale reference set and unsettled
    purchase quantities — including an order table computed under a purchase rule
    that has since been re-approved with different decision fields — never "this
    run has not been released yet". The release conditions (`official_blockers`, a
    released export id) and the audit pack's accepted list are deliberately NOT
    here: they are what the audit reports, not what a workbook marks, and using
    them would deadlock the driver path (D-14, D-16)."""
    run_dir = Path(run_dir)
    reasons = reference_blockers(run_dir)
    purchase = _load_json(run_dir / "culvert" / "reconcile" / "purchase.json")
    if not isinstance(purchase, dict):
        reasons.append(
            "culvert purchase quantities are missing (reconcile/purchase.json): "
            "compute them with kcs culvert --purchase-compute before an order "
            "workbook can be staged (DOC-05, D-09)"
        )
    else:
        # read-only current-table fetch: `approved_rule` joins the stored table
        # directly, never through the takeoff writer that would lock run.json.
        reasons.extend(_purchase_unsettled(purchase, approved_rule(run_dir, "purchase")))
    rows = _load_json(run_dir / "culvert" / "reconcile" / "rows.json")
    if not isinstance(rows, dict):
        reasons.append(
            "no culvert reconcile rows: propose them first "
            "(kcs culvert --reconcile-propose; REC-01, D-01)"
        )
    else:
        for row in _unresolved(rows.get("rows") or []):
            reasons.append(
                "culvert row "
                + str(row.get("row_id") or "(unnamed)")
                + " is "
                + str(row.get("status") or "unresolved")
                + ": "
                + ("; ".join(row.get("unresolved") or []) or "no reason recorded")
                + " (D-16)"
            )
    return reasons


def approved_rule(run_dir, kind: str) -> dict | None:
    """The stored rule table of one kind, only when an approved `culvert_rule`
    token still hashes it — read directly.

    A read-only caller (the audit builder) must not go through
    `takeoff.rule_path`: that guard re-hashes the recorded sources and would write
    a lock into run.json mid-audit. The content rule is the same one
    `takeoff._token_valid_rule` applies (D-13)."""
    from kcs_core.profile import token_valid

    payload = _load_json(Path(run_dir) / "culvert" / "rules" / f"{kind}.json")
    if not isinstance(payload, dict) or not payload:
        return None
    for row in _load_json(Path(run_dir) / "approvals.json") or []:
        if (
            isinstance(row, dict)
            and row.get("gate") == "culvert_rule"
            and str(row.get("kind") or "") == kind
            and token_valid(row, payload)
        ):
            return payload
    return None


def _staged_pairs(entries: list[dict]) -> dict[str, tuple[Path, Path]]:
    """The workbook/PDF pairs of a staged set, by the kinds the manifest names."""
    by_kind = {entry["kind"]: entry["path"] for entry in entries}
    return {
        kind: (by_kind[kind], by_kind[f"{kind}-pdf"])
        for kind in _TARGET_KINDS
        if kind in by_kind and f"{kind}-pdf" in by_kind
    }


def official_blockers(run_dir, export_id, *, require_token: bool = True) -> list[str]:
    """Every D-14 condition that keeps this staged set out of OFFICIAL.

    Empty means the set may be promoted ONCE a current `culvert_release` decision
    covers its exact file hashes (D-15 step 2). Read-only: it re-hashes the staged
    set and re-reads the two PDFs, and it never re-hashes the recorded sources, so
    the audit builder can call it (D-03).

    A member whose bytes moved, a set that is missing a member, a DRAFT set, an
    ungrounded purchase table, an unsettled purchase table or ONE pending
    purchase group (D-08), a missing purchase artefact, a PDF that is not the
    printed form of its workbook, or a missing step-2 decision: each is named,
    none is replaced by a zero or a default, and an earthwork golden is never
    demanded of a culvert set (AUD-03, Pitfall 1).

    `require_token=False` drops ONLY the missing-step-2 reason: the release op
    runs the pre-check for the decision it is about to write, and demanding that
    token there would deadlock it (D-15). `promote_set` and the audit pack keep
    the default and still require a current decision over these hashes."""
    run_dir = Path(run_dir)
    export_id = _export_id_text(export_id)
    reasons: list[str] = []
    run = _load_json(run_dir / "run.json") or {}
    if run.get("status") != "active":
        reasons.append(f"sources: run status {run.get('status')}")
    manifest = export_manifest(run_dir, export_id)
    if not manifest:
        reasons.append(
            f"no recorded export set {export_id!r}: build and export it first "
            "(kcs culvert --output-build --output-export; Pitfall 8, DOC-06)"
        )
        return reasons
    if bool(manifest.get("draft")):
        reasons.append(
            "the staged set is a DRAFT set: a draft preview is never released as the "
            "whole OFFICIAL set (D-14, D-16)"
        )
    purchase_table = approved_rule(run_dir, "purchase")
    if purchase_table is None:
        reasons.append(
            "no approved-and-current purchase rule table (gate culvert_rule kind "
            "purchase): an order quantity that no approved rule grounds is never "
            "released (DOC-05, D-08)"
        )
    purchase = _load_json(run_dir / "culvert" / "reconcile" / "purchase.json")
    if not isinstance(purchase, dict):
        reasons.append(
            "culvert purchase quantities are missing (run/culvert/reconcile/"
            "purchase.json): compute them with kcs culvert --purchase-compute "
            "(DOC-05, D-09)"
        )
    else:
        reasons.extend(_purchase_unsettled(purchase, purchase_table))
    try:
        entries = staged_entries(run_dir, export_id)
    except OutputError as e:
        reasons.extend(e.errors)
        return reasons
    kinds = {entry["kind"] for entry in entries}
    for kind in _RELEASE_KINDS:
        if kind not in kinds:
            reasons.append(
                f"the staged set {export_id} holds no {kind}: a release is the whole "
                "set, never a part (D-14)"
            )
    if not reasons:
        for _kind, (xlsx, pdf) in sorted(_staged_pairs(entries).items()):
            try:
                content_check(xlsx, pdf)
            except OutputError as e:
                reasons.extend(e.errors)
    if (
        require_token
        and not reasons
        and not release_token_current(run_dir, release_payload(export_id, manifest))
    ):
        reasons.append(
            f"the staged set {export_id} holds no approved-and-current "
            "culvert_release decision over these exact file hashes: step 2 of the "
            "two-step approval is still missing, and a closed reference set is step "
            "1 only (D-15, Pitfall 7)"
        )
    return reasons


def promote_set(run_dir, export_id, reviewer, driver: str = "cli") -> list[Path]:
    """Promote the WHOLE D-14 set into one accepted, never-overwritten location.

    All or nothing: the four staged files are re-hashed first, `official_blockers`
    must be empty, and a current `culvert_release` decision must cover those exact
    hashes (`dossier.promote_pair`'s discipline, extended from a pair to a set).
    Only then is anything copied — into ONE set directory so no member can collide
    with an already released file, and any failure deletes what THIS call wrote
    instead of leaving a partial accepted set (D-14, T-12-01).

    The accepted audit is the pack `audit.audit_payload` builds for the same run —
    a pack that is still a draft means the promotion never happened. Returns the
    six paths: two xlsx, two pdf, the audit and the set manifest."""
    from kcs_core import audit

    run_dir = Path(run_dir)
    export_id = _export_id_text(export_id)
    manifest = export_manifest(run_dir, export_id)
    entries = staged_entries(run_dir, export_id)  # re-hashes before anything
    reasons = official_blockers(run_dir, export_id)
    if reasons:
        raise OutputError(
            [f"the staged set {export_id} is not releasable (D-14):", *reasons]
            + ["nothing was promoted"]
        )
    if not release_token_current(run_dir, release_payload(export_id, manifest)):
        raise OutputError(
            [
                f"the staged set {export_id} has no approved culvert_release decision "
                "over its own file hashes: this is step 2 of the two-step approval "
                "(D-15) and a closed reference set is step 1 only"
            ]
        )

    out = _unique_set_dir(run_dir, export_id)
    kinds = {entry["name"]: entry["kind"] for entry in entries}
    written: list[Path] = []
    created = False
    try:
        out.mkdir(parents=True)
        created = True
        for entry in entries:
            dest = out / entry["name"]
            shutil.copy2(entry["path"], dest)
            written.append(dest)
        pack = audit.audit_payload(run_dir)
        if pack.get("kind") != "accepted":
            raise OutputError(
                [
                    "the culvert audit pack is still a draft, so this is not the whole "
                    "OFFICIAL set: "
                    + "; ".join(pack.get("checkpoints") or []) or "no reason recorded"
                ]
            )
        _write_json_atomic(out / _ACCEPTED_AUDIT, pack)
        written.append(out / _ACCEPTED_AUDIT)
        kinds[_ACCEPTED_AUDIT] = "audit"
        _write_json_atomic(
            out / _ACCEPTED_MANIFEST,
            {
                "export_id": export_id,
                "draft": False,
                "set": out.name,
                # Five hashes: a manifest cannot carry its own — it is named here so
                # a reader still sees all six members (D-14).
                "files": [
                    {
                        "name": path.name,
                        "kind": kinds.get(path.name, "output"),
                        "sha256": sha256_file(path),
                    }
                    for path in sorted(written)
                ],
                "manifest": _ACCEPTED_MANIFEST,
            },
        )
    except Exception:
        if created:
            shutil.rmtree(out, ignore_errors=True)
        raise
    return sorted(written + [out / _ACCEPTED_MANIFEST])
