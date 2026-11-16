"""Reference-XLSX import and explicitly conditional round-culvert DRAFT export.

Imported rows and PDF page locators remain unapproved assertions; this module
never extracts dimensions from PDF pages or publishes official quantities.
"""

import ast
import hashlib
import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path

import openpyxl
import pymupdf
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from kcs_core import culvert
from kcs_core.golden import GoldenProfile
from kcs_core.pipe_scan import PIPE_PI
from kcs_core.run import sha256_file

PROFILE_ID = "cong-tron-guide-conditional"
_PROFILE_RULES = (
    ("super-high", "super", None, ("0", "1.5", "0", "0.25", "0.115", "0.2", "2")),
    ("two-openings", "two", None, ("1.85", "32", "0.645", "3.6", "0.45", "2.8", "36")),
    ("diameter-2.0", None, "2.0", ("1.45", "34", "0.435", "3.8", "0.31", "3.0", "40")),
    ("diameter-1.5", None, "1.5", ("0.92", "22", "0.33", "2.4", "0.24", "1.8", "24")),
    ("branch-diameter-1.25", "branch", "1.25", ("0.55", "11", "0.26", "1.4", "0.20", "1.1", "11")),
    ("branch-diameter-1.0", "branch", "1.0", ("0.42", "9.6", "0.24", "1.2", "0.18", "1.0", "10")),
    ("branch-other", "branch", None, ("0.35", "6.5", "0.18", "0.8", "0.14", "0.6", "6")),
    ("main-other", "main", None, ("0.62", "17", "0.285", "1.8", "0.21", "1.4", "18")),
)
_COLUMNS = (
    "STT", "Lý trình", "Tuyến", "Số cửa", "D trong (m)", "t (m)", "L (m)",
    "Đốt thiết kế", "Điều chỉnh đốt mua", "Đốt mua", "K1 thiết kế", "K2 thiết kế",
    "Điều chỉnh K2 mua", "K2 mua", "Gối mua", "Gioăng", "C16 móng (m³)",
    "C16 đầu/cánh/sân (m³)", "C16 tổng (m³)", "C10 (m³)", "Đá dăm (m³)",
    "Bitum diện tích (m²)", "Đoạn thi công", "Căn cứ / ghi chú", "Ghi chú",
)
_PROFILE_HASH = hashlib.sha256(
    json.dumps(
        {"id": PROFILE_ID, "version": "1", "rules": _PROFILE_RULES,
         "source": "docs/cong-tron.md#L35-L57", "rounding": "Decimal ROUND_HALF_UP, 2 dp"},
        ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
).hexdigest()
_UNIT_BY_COLUMN = {"D": "openings", "E": "m", "F": "m", "G": "m", "H": "segments",
                   "I": "segments", "J": "segments", "K": "count", "L": "count",
                   "M": "count", "N": "count", "O": "count", "Q": "m³", "R": "m³",
                   "S": "m³", "T": "m³", "U": "m³", "V": "m²"}


class PipeOrderingError(ValueError):
    """Input or publication error; .errors is compatible with the op envelope."""

    def __init__(self, message):
        super().__init__(message)
        self.errors = [message]


def _formula_decimal(formula):
    if not isinstance(formula, str) or not formula.startswith("=") or len(formula) > 256:
        raise ValueError("formula is not a bounded literal arithmetic expression")
    tree = ast.parse(formula[1:], mode="eval")
    nodes = list(ast.walk(tree))
    if len(nodes) > 64:
        raise ValueError("formula exceeds 64 syntax nodes")

    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            token = ast.get_source_segment(formula[1:], node)
            value = Decimal(token)
            if not value.is_finite():
                raise ValueError("non-finite numeric literal")
            return value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            return left / right
        raise ValueError("formula contains an unsupported expression")

    value = evaluate(tree.body)
    if not value.is_finite():
        raise ValueError("formula result is non-finite")
    return value


def _cell_number(record):
    """Return a literal or safe formula proposal; never use a formula cache."""
    if record.get("formula"):
        try:
            return _formula_decimal(record["formula"])
        except (ArithmeticError, SyntaxError, TypeError, ValueError, InvalidOperation):
            return None
    raw = record.get("raw")
    if raw is None or not str(raw).strip():
        return None
    try:
        value = Decimal(str(raw).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None
    return value if value.is_finite() else None


def _integer(record, *, positive=False):
    value = _cell_number(record)
    if value is None or value != value.to_integral_value() or value < (1 if positive else 0):
        return None
    return int(value)


def _plain(value):
    if value is None:
        return ""
    return str(value)


def _route(value):
    if value is None:
        return None, None
    text = unicodedata.normalize("NFD", str(value).casefold())
    text = "".join(char for char in text if unicodedata.category(char) != "Mn").replace("đ", "d")
    token = " ".join(text.replace("_", " ").replace("-", " ").split())
    if token in {"tuyen chinh", "main", "main route", "tuyen chinh tuyen"}:
        return "Tuyến chính", "main"
    if token in {"duong gom", "gom", "branch", "service road"}:
        return "Đường gom", "branch"
    if token in {"sieu cao", "super high", "sieu cao d750"}:
        return "Siêu cao", "super"
    return None, None


def _decimal(value):
    if value is None:
        return None
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None
    return parsed if parsed.is_finite() else None


def _record_row(ws_formula, ws_cached, row_index, source_hash):
    cells = {
        get_column_letter(col): culvert.cell_record(
            ws_cached, ws_formula, f"{get_column_letter(col)}{row_index}", ws_formula.title
        )
        for col in range(1, 26)
    }
    values = [cells[get_column_letter(col)] for col in range(1, 26)]
    if not any(cell.get("raw") is not None or cell.get("formula") for cell in values):
        return None
    if any("total" in str(cell.get("raw", "")).casefold() or "tổng" in str(cell.get("raw", "")).casefold()
           for cell in values[:3]):
        return None
    station = _plain(cells["B"].get("raw") if not cells["B"].get("formula") else None)
    route_label, route_key = _route(
        cells["C"].get("raw") if not cells["C"].get("formula") else None
    )
    row_id = f"{source_hash}:{ws_formula.title}:{row_index}"
    issue = []
    if not station:
        issue.append("missing_station")
    if route_label is None:
        issue.append("unknown_route")
    openings = _integer(cells["D"], positive=True)
    if openings is None:
        issue.append("invalid_openings")
    diameter, wall, length = (_cell_number(cells[key]) for key in ("E", "F", "G"))
    for name, value in (("diameter", diameter), ("wall", wall), ("length", length)):
        if value is None or value <= 0:
            issue.append(f"invalid_{name}")
    counts = {key: _integer(cells[col]) for key, col in (("segments", "H"), ("k1", "K"), ("k2", "L"))}
    for key, value in counts.items():
        if value is None:
            issue.append(f"missing_or_invalid_{key}")
    return {
        "row_id": row_id, "source_row": row_index, "station": station,
        "route": route_label, "route_key": route_key, "openings": openings,
        "diameter": diameter, "wall": wall, "length": length, "counts": counts,
        "cells": cells, "issues": issue, "valid": not issue,
    }


def _raw_cell(row, column):
    record = row["cells"][column]
    return record.get("formula") or record.get("raw")


def counts_value(row, column):
    return row["counts"][{"H": "segments", "K": "k1", "L": "k2"}[column]]


def _profile_branch(row):
    for name, route, diameter, rates in _PROFILE_RULES:
        if route == "super" and row["route_key"] == "super":
            return name, tuple(map(Decimal, rates))
        if route == "two" and row["openings"] == 2:
            return name, tuple(map(Decimal, rates))
        if route == "main" and row["route_key"] == "main":
            return name, tuple(map(Decimal, rates))
        if route == "branch" and row["route_key"] == "branch":
            if diameter is None or row["diameter"] == Decimal(diameter):
                return name, tuple(map(Decimal, rates))
        if route is None and diameter is not None and row["diameter"] == Decimal(diameter):
            return name, tuple(map(Decimal, rates))
    return None, None


def _calculate(row, profile):
    result = {"candidates": {}, "steps": [], "pending": [], "issues": []}
    profile_rates = {}

    def add_step(field, formula, operands, candidate, *, rates=None, rounding="none", branch=None,
                 record=None, reason=None, alternative=None, delta=None):
        record = record or {}
        result["steps"].append({
            "field": field, "formula": formula, "operands": [str(value) for value in operands],
            "rate": str(next(iter(rates.values()))) if rates else None,
            "rates": {key: str(value) for key, value in (rates or {}).items()},
            "profile_rates": {key: str(value) for key, value in profile_rates.items()},
            "rounding": rounding, "branch": branch,
            "candidate": str(candidate) if candidate is not None else None,
            "alternative": str(alternative) if alternative is not None else None,
            "delta_override_minus_rate": str(delta) if delta is not None else None,
            "locator": record.get("locator"), "source_formula": record.get("formula"),
            "source_value": record.get("raw"), "source_cache": record.get("cached"),
            "source_operands": record.get("operands", []),
            "unit": _UNIT_BY_COLUMN.get(field), "reason": reason,
        })

    if not row["valid"]:
        result["pending"].append("invalid_required_inputs")
        return result

    counts, length = row["counts"], row["length"]
    openings, k2 = row["openings"], counts["k2"]
    q_record = row["cells"]["Q"]
    q_raw = q_record.get("raw")
    q_supplied = not q_record.get("formula") and q_raw is not None and str(q_raw).strip() != ""
    q_override = _decimal(q_raw) if q_supplied else None
    invalid_q = q_supplied and (q_override is None or q_override < 0)
    q_reason = "invalid manual foundation override; profile rate not substituted" if invalid_q else None
    if invalid_q:
        result["pending"].append("invalid_manual_foundation_override")
        result["issues"].append({
            "kind": "invalid_manual_foundation_override", "locator": q_record["locator"],
            "source_formula": q_record.get("formula"), "source_value": q_raw,
            "source_cache": q_record.get("cached"), "reason": q_reason,
        })

    result["candidates"].update({"H": counts["segments"], "K": counts["k1"], "L": k2, "P": None})
    for field, value in (("H", counts["segments"]), ("K", counts["k1"]), ("L", k2)):
        add_step(field, "supplied design count", [value], value,
                 branch="design input", record=row["cells"][field])

    if profile is None:
        result["pending"].append("conditional_profile_not_selected")
        q_candidate = q_override if q_supplied and not invalid_q else None
        if q_candidate is not None:
            result["candidates"]["Q"] = q_candidate
        add_step("I", "IF(L>=50,-n,0)", [length, openings], None, branch="not selected",
                 record=row["cells"]["I"], reason="conditional profile not selected")
        add_step("J", "H+I", [counts["segments"], _raw_cell(row, "I")], None, branch="not selected",
                 record=row["cells"]["J"], reason="conditional profile not selected")
        add_step("M", "IF(K2>=20,-2,IF(K2>=8,-1,0))", [k2], None, branch="not selected",
                 record=row["cells"]["M"], reason="conditional profile not selected")
        add_step("N", "K2+M", [k2, _raw_cell(row, "M")], None, branch="not selected",
                 record=row["cells"]["N"], reason="conditional profile not selected")
        add_step("O", "K1+N", [counts["k1"], _raw_cell(row, "N")], None, branch="not selected",
                 record=row["cells"]["O"], reason="conditional profile not selected")
        add_step("Q", "ROUND(L*r_C16,2) or retained manual value", [length], q_candidate,
                 branch="not selected", record=q_record, reason=q_reason or "conditional profile not selected")
        for field, formula, operands in (
            ("R", "h_C16 once for both heads", []), ("S", "Q+R", []),
            ("T", "ROUND(L*r_C10+h_C10,2)", [length]),
            ("U", "ROUND(L*r_stone+h_stone,2)", [length]),
            ("V", "ROUND(PI*(D+2*t)*L*n,2)+A_heads", [row["diameter"], row["wall"], length, openings]),
        ):
            add_step(field, formula, operands, None, branch="not selected",
                     record=row["cells"].get(field), reason="conditional profile not selected")
        return result

    branch, rates = _profile_branch(row)
    if rates is None:
        result["pending"].append("no_profile_branch")
        q_candidate = q_override if q_supplied and not invalid_q else None
        if q_candidate is not None:
            result["candidates"]["Q"] = q_candidate
        for field, formula in (("I", "IF(L>=50,-n,0)"), ("J", "H+I"),
                               ("M", "IF(K2>=20,-2,IF(K2>=8,-1,0))"),
                               ("N", "K2+M"), ("O", "K1+N"), ("Q", "ROUND(L*r_C16,2)"),
                               ("R", "h_C16 once for both heads"), ("S", "Q+R"),
                               ("T", "ROUND(L*r_C10+h_C10,2)"),
                               ("U", "ROUND(L*r_stone+h_stone,2)"),
                               ("V", "ROUND(PI*(D+2*t)*L*n,2)+A_heads")):
            add_step(field, formula, [], q_candidate if field == "Q" else None,
                     branch="no matching profile branch", record=row["cells"].get(field),
                     reason="no matching profile branch")
        return result

    r_c16, h_c16, r_c10, h_c10, r_stone, h_stone, a_heads = rates
    profile_rates = dict(zip(
        ("r_C16", "h_C16", "r_C10", "h_C10", "r_stone", "h_stone", "A_heads"), rates
    ))
    adjustment_segments = -openings if length >= 50 else 0
    adjustment_k2 = -2 if k2 >= 20 else (-1 if k2 >= 8 else 0)
    purchased_segments = counts["segments"] + adjustment_segments
    purchased_k2 = k2 + adjustment_k2
    purchases = {"I": adjustment_segments, "J": purchased_segments,
                 "M": adjustment_k2, "N": purchased_k2, "O": counts["k1"] + purchased_k2}
    negative_procurement = min(purchases["J"], purchases["N"], purchases["O"]) < 0
    procurement_steps = (
        ("I", "IF(L>=50,-n,0)", [length, openings], adjustment_segments),
        ("J", "H+I", [counts["segments"], adjustment_segments], purchased_segments),
        ("M", "IF(K2>=20,-2,IF(K2>=8,-1,0))", [k2], adjustment_k2),
        ("N", "K2+M", [k2, adjustment_k2], purchased_k2),
        ("O", "K1+N", [counts["k1"], purchased_k2], purchases["O"]),
    )
    for field, formula, operands, candidate in procurement_steps:
        add_step(field, formula, operands, candidate, branch=branch, record=row["cells"][field],
                 reason="negative procurement count; candidate excluded" if negative_procurement else None)
    if negative_procurement:
        result["pending"].append("negative_procurement_count")
        result["issues"].append({
            "kind": "negative_procurement_count", "branch": branch,
            "candidate_counts": purchases, "reason": "negative purchase quantities are excluded",
        })
        return result
    result["candidates"].update(purchases)
    add_step("P", "unsupported gasket basis", [], None, branch=branch, record=row["cells"]["P"],
             reason="source procurement formula is not an approved gasket basis")

    rounding = GoldenProfile()
    q_calc = rounding.round_report(length * r_c16)
    q = q_override if q_supplied and not invalid_q else (None if invalid_q else q_calc)
    r = h_c16
    s = q + r if q is not None else None
    t = rounding.round_report(length * r_c10 + h_c10)
    u = rounding.round_report(length * r_stone + h_stone)
    v_body = rounding.round_report(PIPE_PI * (row["diameter"] + 2 * row["wall"]) * length * openings)
    v = v_body + a_heads
    result["candidates"].update({"Q": q, "R": r, "S": s, "T": t, "U": u, "V": v})
    result["profile_branch"] = branch
    result["q_uniform_alternative"] = q_calc
    result["q_override"] = q_override if q_supplied and not invalid_q else None
    add_step("Q", "ROUND(L*r_C16,2)", [length, r_c16], q,
             rates={"r_C16": r_c16}, rounding="ROUND_HALF_UP; 2 dp",
             branch=branch, record=q_record, reason=q_reason,
             alternative=q_calc, delta=(q - q_calc) if q_supplied and not invalid_q else None)
    add_step("R", "h_C16 once for both heads", [h_c16], r,
             rates={"h_C16": h_c16}, rounding="none; one lump for both heads",
             branch=branch, record=row["cells"]["R"])
    add_step("S", "Q+R", [q, r] if q is not None else [r], s,
             rounding="none; exact Decimal addition", branch=branch,
             record=row["cells"]["S"], reason="manual Q is pending" if q is None else None)
    add_step("T", "ROUND(L*r_C10+h_C10,2)", [length, r_c10, h_c10], t,
             rates={"r_C10": r_c10, "h_C10": h_c10}, rounding="ROUND_HALF_UP; 2 dp",
             branch=branch, record=row["cells"]["T"])
    add_step("U", "ROUND(L*r_stone+h_stone,2)", [length, r_stone, h_stone], u,
             rates={"r_stone": r_stone, "h_stone": h_stone}, rounding="ROUND_HALF_UP; 2 dp",
             branch=branch, record=row["cells"]["U"])
    add_step("V", "ROUND(PI*(D+2*t)*L*n,2)+A_heads",
             [PIPE_PI, row["diameter"], row["wall"], length, openings, a_heads], v,
             rates={"A_heads": a_heads}, rounding="ROUND_HALF_UP; 2 dp on body area; add head lump once",
             branch=branch, record=row["cells"]["V"])
    result["pending"].append("engineering_approval_required")
    return result


def _read_reference(reference):
    formula_wb = openpyxl.load_workbook(reference, read_only=True, data_only=False, keep_links=False)
    cached_wb = None
    try:
        cached_wb = openpyxl.load_workbook(reference, read_only=True, data_only=True, keep_links=False)
        if "Chi_Tiet_Cong" not in formula_wb.sheetnames:
            raise PipeOrderingError("reference workbook is missing Chi_Tiet_Cong")
        ws_f, ws_c = formula_wb["Chi_Tiet_Cong"], cached_wb["Chi_Tiet_Cong"]
        rows = []
        digest = sha256_file(reference)
        for row_index in range(6, ws_f.max_row + 1):
            row = _record_row(ws_f, ws_c, row_index, digest)
            if row is not None:
                rows.append(row)
        claims = []
        for sheet_name in formula_wb.sheetnames:
            if not sheet_name.startswith("Nguon_Boc_Tach_"):
                continue
            sheet_f, sheet_c = formula_wb[sheet_name], cached_wb[sheet_name]
            for row_index in range(5, sheet_f.max_row + 1):
                records = [culvert.cell_record(sheet_c, sheet_f, f"{get_column_letter(col)}{row_index}", sheet_name)
                           for col in range(1, 10)]
                values = [record.get("formula") or record.get("raw") for record in records]
                if not any(value is not None for value in values):
                    continue
                claims.append({"sheet": sheet_name, "row": row_index, "values": values,
                               "cells": records, "verified": False})
        source_evidence = []
        for sheet_name in formula_wb.sheetnames:
            if sheet_name == "Chi_Tiet_Cong" or sheet_name.startswith("Nguon_Boc_Tach_"):
                continue
            sheet_f, sheet_c = formula_wb[sheet_name], cached_wb[sheet_name]
            for row_index in range(1, sheet_f.max_row + 1):
                for column in range(1, sheet_f.max_column + 1):
                    address = f"{get_column_letter(column)}{row_index}"
                    record = culvert.cell_record(sheet_c, sheet_f, address, sheet_name)
                    if record.get("raw") is None and not record.get("formula"):
                        continue
                    source_evidence.append({
                        "locator": record["locator"], "raw": record.get("raw"),
                        "formula": record.get("formula"), "cached": record.get("cached"),
                        "operands": record.get("operands", []),
                        "status": "UNCONFIRMED — imported reference-sheet evidence",
                    })
        metadata = {
            "title": ws_f["A1"].value,
            "headers": [ws_f.cell(5, col).value for col in range(1, 26)],
            "group_header": ws_f["H4"].value,
            "k2_adjustment_formulas": sorted({
                row["cells"]["M"].get("formula") for row in rows
                if row["cells"]["M"].get("formula")
            }),
            "sheet_names": list(formula_wb.sheetnames),
            "reference_evidence": source_evidence,
        }
        return rows, claims, metadata
    finally:
        formula_wb.close()
        if cached_wb is not None:
            cached_wb.close()


def _claim_key(identifier, station, route):
    numeric_id = _decimal(identifier)
    text_id = str(identifier).strip().casefold() if identifier is not None else ""
    normalized_id = ("number", str(numeric_id.normalize())) if numeric_id is not None else ("text", text_id)
    if not text_id or not station or not route:
        return None
    return normalized_id, station.strip().casefold(), route


def _page_claim_in_range(value, page_count):
    number = _decimal(value)
    if number is not None and number == number.to_integral_value():
        return 1 <= number <= page_count
    match = re.fullmatch(r"\s*(?:(?:p(?:age)?\.?|trang)\s*:?\s*)?(\d+)\s*(?:[-–]\s*(\d+))?\s*", str(value or ""), re.IGNORECASE)
    if not match:
        return False
    first = int(match.group(1))
    last = int(match.group(2) or first)
    return 1 <= first <= last <= page_count


def _claims_for_row(row, claims, pdf_hash, page_count, row_key_counts, claim_key_counts):
    matched, issues = [], []
    key = _claim_key(_raw_cell(row, "A"), row["station"], row["route_key"])
    for claim in claims:
        vals = claim["values"]
        route_key = _route(vals[2])[1]
        claim_key = _claim_key(vals[0], _plain(vals[1]), route_key)
        if key is not None and claim_key == key and row_key_counts.get(key) == 1 and claim_key_counts.get(key) == 1:
            matched.append(claim)
    if len(matched) > 1:
        issues.extend({"kind": "ambiguous_source_claim", "claim": claim["sheet"], "row": claim["row"],
                       "locator": {"sheet": claim["sheet"], "address": f"A{claim['row']}"}}
                      for claim in matched)
        return [], issues
    for claim in matched:
        claim["pdf_hash"] = pdf_hash
        page_value = claim["values"][5]
        claim["page_claim"] = page_value
        claim["page_numbering"] = "1-based imported claim; not verified extraction"
        claim["page_in_range"] = _page_claim_in_range(page_value, page_count)
        if len(matched) > 1:
            issues.append({"kind": "ambiguous_source_claim", "claim": claim["sheet"], "row": claim["row"]})
        if not claim["page_in_range"]:
            issues.append({"kind": "page_claim_out_of_range_or_invalid", "claim": claim["sheet"], "row": claim["row"]})
    return matched, issues


def _literal(value):
    text = "" if value is None else str(value)
    return "".join(
        f"\\u{ord(char):04x}" if ord(char) < 32 and char not in "\\t\\n\\r" else char
        for char in text
    )


def _write_cell(cell, value):
    if value is None:
        cell.value = None
    elif isinstance(value, bool):
        cell.value = value
    elif isinstance(value, Decimal):
        cell.value = float(value)
        cell.number_format = "0.00"
    elif isinstance(value, int) and not isinstance(value, bool):
        cell.value = value
        cell.number_format = "0"
    else:
        cell.value = _literal(value)
        cell.data_type = "s"


def _format_sheet(ws, widths=None):
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 30
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="375A7F")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for col in range(1, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(col)].width = (widths or {}).get(col, 18)


def _export(output, rows, claims, pdf_hash, page_count, reference_hash, pdf_path, profile, metadata):
    workbook = openpyxl.Workbook()
    detail = workbook.active
    detail.title = "Chi_Tiet_Cong"
    detail.append(["DRAFT / CHƯA XÁC NHẬN — nhập từ workbook tham chiếu, KHÔNG phải bóc tách PDF"])
    detail.merge_cells(start_row=1, start_column=1, end_row=1, end_column=25)
    detail.append([None] * 25)
    detail.append([None] * 25)
    detail.append(["Identity / route", None, None, None, "Dimensions", None, None,
                   "Design / procurement counts", None, None, None, None, None, None, None,
                   "Gasket", "C16 / C10 / material proposals", None, None, None, None, None,
                   "Construction / provenance", None])
    for start, end in ((1, 4), (5, 7), (8, 15), (16, 16), (17, 22), (23, 25)):
        if start < end:
            detail.merge_cells(start_row=4, start_column=start, end_row=4, end_column=end)
    detail.append(list(_COLUMNS))
    total_fields = ("D", "G", "H", "I", "J", "K", "L", "M", "N", "O", "Q", "R", "S", "T", "U", "V")
    route_accumulators = {
        key: {"rows": 0, "valid_rows": 0, "sums": {}, "counts": {}}
        for key in ("Tuyến chính", "Đường gom", "Siêu cao")
    }
    main_accumulator = {"rows": 0, "valid_rows": 0, "sums": {}, "counts": {}}

    def accumulate(bucket, row, calc):
        bucket["rows"] += 1
        if not row["valid"]:
            return
        bucket["valid_rows"] += 1
        values = {"D": row["openings"], "G": row["length"], **calc["candidates"]}
        for field in total_fields:
            value = values.get(field)
            if isinstance(value, (Decimal, int)) and not isinstance(value, bool):
                bucket["sums"][field] = bucket["sums"].get(field, Decimal(0)) + Decimal(value)
                bucket["counts"][field] = bucket["counts"].get(field, 0) + 1

    def completed_totals(bucket):
        count = bucket["valid_rows"]
        return {
            field: bucket["sums"][field]
            for field in total_fields
            if count and bucket["counts"].get(field, 0) == count
        }

    all_steps, issues, claim_rows, provenance = [], [], [], []
    duplicate_keys = {}
    row_key_counts, claim_key_counts = {}, {}
    for row in rows:
        key = (row["route_key"], row["station"])
        duplicate_keys[key] = duplicate_keys.get(key, 0) + 1
        source_key = _claim_key(_raw_cell(row, "A"), row["station"], row["route_key"])
        if source_key is not None:
            row_key_counts[source_key] = row_key_counts.get(source_key, 0) + 1
    for claim in claims:
        values = claim["values"]
        source_key = _claim_key(values[0], _plain(values[1]), _route(values[2])[1])
        if source_key is not None:
            claim_key_counts[source_key] = claim_key_counts.get(source_key, 0) + 1
    for row in rows:
        calc = _calculate(row, profile)
        row_claims, claim_issues = _claims_for_row(
            row, claims, pdf_hash, page_count, row_key_counts, claim_key_counts
        )
        if duplicate_keys.get((row["route_key"], row["station"]), 0) > 1:
            row["issues"].append("ambiguous_duplicate_route_station")
            row["valid"] = False
            prior_issues = calc.get("issues", [])
            calc = _calculate(row, profile)
            calc.setdefault("issues", []).extend(prior_issues)
        all_steps.extend({"row_id": row["row_id"], **step} for step in calc["steps"])
        issues.extend({"row_id": row["row_id"], "issue": issue} for issue in row["issues"] + calc["pending"])
        issues.extend({"row_id": row["row_id"], **item} for item in calc.get("issues", []))
        p_cell = row["cells"]["P"]
        if p_cell.get("formula") or p_cell.get("raw") is not None:
            issues.append({"row_id": row["row_id"], "kind": "gasket_basis_unsupported",
                           "locator": p_cell["locator"], "source_formula": p_cell.get("formula"),
                           "source_value": p_cell.get("raw"),
                           "reason": "reference procurement formula is not an approved gasket basis"})
        candidate_by_column = {
            "A": _cell_number(row["cells"]["A"]), "B": row["station"], "C": row["route"],
            "D": row["openings"], "E": row["diameter"], "F": row["wall"], "G": row["length"],
            **{column: calc["candidates"].get(column) for column in "HIJKLMNO PQRSTUVWXYZ".replace(" ", "")},
        }
        q_override_value = calc.get("q_override")
        if q_override_value is not None:
            alternative = calc.get("q_uniform_alternative")
            issues.append({
                "row_id": row["row_id"], "kind": "manual_foundation_override",
                "locator": row["cells"]["Q"]["locator"], "source_value": str(q_override_value),
                "candidate": str(q_override_value),
                "rate_alternative": str(alternative) if alternative is not None else None,
                "delta": str(q_override_value - alternative) if alternative is not None else None,
                "basis": _raw_cell(row, "X"),
                "status": "UNCONFIRMED manual reference value",
            })
        for column, record in row["cells"].items():
            candidate = candidate_by_column.get(column)
            cached_number = _decimal(record.get("cached"))
            if record.get("formula") and cached_number is not None and candidate is not None:
                if Decimal(str(candidate)) != cached_number:
                    issues.append({
                        "row_id": row["row_id"], "kind": "source_cache_vs_candidate_difference",
                        "locator": record["locator"], "formula": record["formula"],
                        "cached": str(cached_number), "candidate": str(candidate),
                    })
            source_number = _cell_number(record)
            difference = (
                candidate - source_number
                if isinstance(candidate, (Decimal, int)) and isinstance(source_number, (Decimal, int))
                else None
            )
            step = next((step for step in calc["steps"] if step["field"] == column), None)
            reason = step.get("reason") if step else None
            if reason is None and candidate is None:
                reason = (
                    "formula not evaluated; cached value is not trusted" if record.get("formula") else
                    "no usable source value or profile-dependent candidate"
                )
            provenance.append({
                "row_id": row["row_id"], "field": column, "locator": record["locator"],
                "raw": record.get("raw"), "formula": record.get("formula"),
                "cached": record.get("cached"), "operands": record.get("operands", []),
                "source_value": str(source_number) if source_number is not None else None,
                "candidate": str(candidate) if candidate is not None else None,
                "difference": str(difference) if difference is not None else None,
                "unit": _UNIT_BY_COLUMN.get(column), "reason": reason,
                "profile": profile, "branch": step.get("branch") if step else calc.get("profile_branch"),
                "rate": step.get("rate") if step else None,
                "rates": step.get("rates", {}) if step else {},
                "rounding": step.get("rounding") if step else "not calculated",
                "calculation": step,
                "approval": "UNCONFIRMED",
            })
        issues.extend({"row_id": row["row_id"], **item} for item in claim_issues)
        for claim in row_claims:
            claim_rows.append([row["row_id"], claim["sheet"], claim["row"],
                               *claim["values"], pdf_hash, claim["page_numbering"],
                               claim["page_in_range"], "UNCONFIRMED — imported assertion",
                               json.dumps([{
                                   "field": get_column_letter(index), "locator": cell["locator"],
                                   "raw": cell.get("raw"), "formula": cell.get("formula"),
                                   "cached": cell.get("cached"), "status": "UNCONFIRMED",
                               } for index, cell in enumerate(claim["cells"], 1)], ensure_ascii=False)])
        c = calc["candidates"]
        route_bucket = route_accumulators.setdefault(
            row["route"] or "UNKNOWN / PENDING",
            {"rows": 0, "valid_rows": 0, "sums": {}, "counts": {}},
        )
        accumulate(route_bucket, row, calc)
        accumulate(main_accumulator, row, calc)
        cells = row["cells"]
        source_a = _cell_number(cells["A"])
        invalid_q = "invalid_manual_foundation_override" in calc["pending"]
        q_display = None if invalid_q else (c.get("Q") if c.get("Q") is not None else _raw_cell(row, "Q"))
        s_display = None if invalid_q else (c.get("S") if c.get("S") is not None else _raw_cell(row, "S"))
        review_pending = any(issue != "engineering_approval_required" for issue in calc["pending"])
        row_status = "INVALID / EXCLUDED" if not row["valid"] else (
            "PENDING / REVIEW" if review_pending else "DRAFT / UNCONFIRMED"
        )
        vals = [source_a if source_a is not None else _raw_cell(row, "A"),
                row["station"] or _raw_cell(row, "B"), row["route"] or "UNKNOWN / PENDING",
                row["openings"] if row["openings"] is not None else _raw_cell(row, "D"),
                row["diameter"] if row["diameter"] is not None else _raw_cell(row, "E"),
                row["wall"] if row["wall"] is not None else _raw_cell(row, "F"),
                row["length"] if row["length"] is not None else _raw_cell(row, "G"),
                c.get("H", counts_value(row, "H")), c.get("I", _raw_cell(row, "I")),
                c.get("J", _raw_cell(row, "J")), c.get("K", counts_value(row, "K")),
                c.get("L", counts_value(row, "L")), c.get("M", _raw_cell(row, "M")),
                c.get("N", _raw_cell(row, "N")), c.get("O", _raw_cell(row, "O")), None,
                q_display,
                c.get("R", _raw_cell(row, "R")),
                s_display,
                c.get("T", _raw_cell(row, "T")),
                c.get("U", _raw_cell(row, "U")), c.get("V", _raw_cell(row, "V")),
                _raw_cell(row, "W"),
                f"{_raw_cell(row, 'X') or ''}; imported {row['row_id']}; profile={profile or 'not selected'}; branch={calc.get('profile_branch', 'pending')}; status={row_status}; unconfirmed",
                (_raw_cell(row, "Y") or "Source workbook row " + str(row["source_row"])
                 + "; PDF page claims unverified")
                + ("; pending=" + ",".join(calc["pending"]) if calc["pending"] else "")]
        output_row = detail.max_row + 1
        for column, value in enumerate(vals, 1):
            _write_cell(detail.cell(output_row, column), value)
    main_totals = completed_totals(main_accumulator)
    total_row = detail.max_row + 1
    total_values = [
        f"Rows: {main_accumulator['valid_rows']} valid / {main_accumulator['rows']} imported",
        "DRAFT PREVIEW TOTAL", "ALL ROUTES", main_totals.get("D"), None, None, main_totals.get("G"),
        main_totals.get("H"), main_totals.get("I"), main_totals.get("J"), main_totals.get("K"),
        main_totals.get("L"), main_totals.get("M"), main_totals.get("N"), main_totals.get("O"),
        None, main_totals.get("Q"), main_totals.get("R"), main_totals.get("S"), main_totals.get("T"),
        main_totals.get("U"), main_totals.get("V"), None,
        "DRAFT preview only; totals require complete candidate coverage",
        "Invalid/pending rows remain excluded; approved totals are null",
    ]
    for column, value in enumerate(total_values, 1):
        cell = detail.cell(total_row, column)
        _write_cell(cell, value)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="D9EAF7")
    route_totals = {
        route: completed_totals(route_accumulators[route])
        for route in ("Tuyến chính", "Đường gom", "Siêu cao")
    }
    detail.freeze_panes = "G6"
    detail.auto_filter.ref = f"A5:Y{detail.max_row}"
    detail.row_dimensions[1].height = 32
    detail["A1"].font = Font(bold=True, color="9C0006", size=14)
    for cell in detail[4]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="375A7F")
        cell.alignment = Alignment(wrap_text=True)
    for cell in detail[5]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="375A7F")
        cell.alignment = Alignment(wrap_text=True)
    for idx, width in enumerate((8, 18, 18, 10, 12, 10, 12, 12, 12, 12, 12, 12, 12, 12, 12,
                                 12, 14, 14, 14, 14, 14, 14, 16, 40, 50), 1):
        detail.column_dimensions[get_column_letter(idx)].width = width
    for row_idx in range(6, detail.max_row + 1):
        for col_idx in range(4, 23):
            detail.cell(row_idx, col_idx).number_format = "0.00"

    for name, route in (("Tuyen_Chinh", "Tuyến chính"), ("Duong_Gom", "Đường gom"), ("Sieu_Cao", "Siêu cao")):
        ws = workbook.create_sheet(name)
        ws.append(["DRAFT route preview", "UNCONFIRMED; approved totals remain null"])
        ws.append(["STT", "Station", "Openings", "Length (m)", "Segments design", "Segment adjustment",
                   "Segments purchased", "K1 design", "K2 design", "K2 adjustment", "K2 purchased",
                   "Supports purchased", "C16 foundation (m³)", "C16 heads (m³)", "C16 total (m³)",
                   "C10 (m³)", "Stone (m³)", "Bitumen area (m²)", "Source rows", "Row status", "Approved total"])
        for row in rows:
            if row["route"] != route:
                continue
            calc = _calculate(row, profile)
            c = calc["candidates"]
            source_stt = _cell_number(row["cells"]["A"])
            vals = [source_stt if source_stt is not None else _raw_cell(row, "A"),
                    row["station"], row["openings"], row["length"], c.get("H"), c.get("I"), c.get("J"),
                    c.get("K"), c.get("L"), c.get("M"), c.get("N"), c.get("O"), c.get("Q"), c.get("R"),
                    c.get("S"), c.get("T"), c.get("U"), c.get("V"), 1,
                    "INVALID / EXCLUDED" if not row["valid"] else (
                        "PENDING / REVIEW" if any(issue != "engineering_approval_required" for issue in calc["pending"])
                        else "DRAFT / UNCONFIRMED"
                    ), None]
            output_row = ws.max_row + 1
            for column, value in enumerate(vals, 1):
                _write_cell(ws.cell(output_row, column), value)
        route_bucket = route_accumulators[route]
        route_sum = route_totals[route]
        summary_values = [
            f"Rows: {route_bucket['valid_rows']} valid / {route_bucket['rows']} imported",
            "DRAFT PREVIEW TOTAL", None, route_sum.get("G"), route_sum.get("H"), route_sum.get("I"),
            route_sum.get("J"), route_sum.get("K"), route_sum.get("L"), route_sum.get("M"),
            route_sum.get("N"), route_sum.get("O"), route_sum.get("Q"), route_sum.get("R"),
            route_sum.get("S"), route_sum.get("T"), route_sum.get("U"), route_sum.get("V"),
            route_bucket["rows"], "DRAFT preview only; totals require complete candidate coverage", None,
        ]
        summary_row = ws.max_row + 1
        for column, value in enumerate(summary_values, 1):
            cell = ws.cell(summary_row, column)
            _write_cell(cell, value)
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="D9EAF7")
        for cell in ws[1]:
            cell.font = Font(bold=True, color="9C0006")
        _format_sheet(ws)

    explanation = workbook.create_sheet("Dien_Giai_Cong_Thuc")
    explanation.append(["Rule", "Proposal / limitation"])
    for item in (
        ("Profile", f"{profile or 'not selected'}; version={'1' if profile else 'pending'}; rule_sha256={_PROFILE_HASH if profile else 'pending'}; conditional rule locator docs/cong-tron.md#L35-L57"),
        ("Branch order", "Super high; two openings; D=2.0; D=1.5; branch D=1.25; branch D=1.0; branch other; main other"),
        ("Rounding", "Decimal ROUND_HALF_UP at the documented individual report steps; no Python round()"),
        ("Procurement", "Design counts remain separate; I/J and M/N/O are procurement proposals only"),
        ("Gasket", "P is null: the reference J-based formula is not engineering evidence for gaskets"),
        ("Conversion", "No bitumen kg/drum, support volume or valuation conversion is inferred"),
        ("Approval", "All imported evidence and profile calculations are unconfirmed; approved totals remain null"),
        ("PDF", "Only PDF identity/hash/page count read; no OCR, page rendering or dimension extraction"),
    ):
        explanation.append(item)
    _format_sheet(explanation)

    basis = workbook.create_sheet("Can_Cu_Ky_Thuat_PDF")
    basis.append(["Evidence", "Value", "Status"])
    for item in (("PDF path", pdf_path, "selected source identity only"), ("PDF SHA-256", pdf_hash, "identity"),
                 ("Page count", page_count, "metadata only"), ("PDF measurement", None, "NOT EXTRACTED"),
                 ("Reference XLSX SHA-256", reference_hash, "read-only source")):
        basis.append([item[0], item[1], item[2]])
    _format_sheet(basis)

    covered_claims = {(claim[1], claim[2]) for claim in claim_rows}
    for claim in claims:
        if (claim["sheet"], claim["row"]) in covered_claims:
            continue
        in_range = _page_claim_in_range(claim["values"][5], page_count)
        claim_rows.append([None, claim["sheet"], claim["row"], *claim["values"], pdf_hash,
                           "1-based imported claim; not verified extraction", in_range,
                           "UNCONFIRMED — unmatched or ambiguous reference claim",
                           json.dumps([{
                               "field": get_column_letter(index), "locator": cell["locator"],
                               "raw": cell.get("raw"), "formula": cell.get("formula"),
                               "cached": cell.get("cached"), "status": "UNCONFIRMED",
                           } for index, cell in enumerate(claim["cells"], 1)], ensure_ascii=False)])
        issues.append({"row_id": None, "kind": "unmatched_or_ambiguous_source_claim",
                       "claim": f"{claim['sheet']}!A{claim['row']}",
                       "locator": {"sheet": claim["sheet"], "address": f"A{claim['row']}"}})
    source_sheet = workbook.create_sheet("Nguon_Boc_Tach")
    source_sheet.append(["Reference row", "Map sheet", "Map row", "STT", "Station", "Route", "Openings",
                         "Length", "Claimed PDF page/range", "Title", "Dimension excerpt", "Structural basis",
                         "PDF hash", "Page claim status", "Page claim in range", "Approval",
                         "Input cell locators A:I"])
    for claim in claim_rows:
        output_row = source_sheet.max_row + 1
        for column, value in enumerate(claim, 1):
            _write_cell(source_sheet.cell(output_row, column), value)
    _format_sheet(source_sheet)

    audit = workbook.create_sheet("Doi_Soat")
    audit.append(["Kind", "Row ID", "Locator / scope", "Source formula/cache/value/operands",
                  "Candidate / difference / reason", "Status"])
    for item in issues:
        locator = item.get("locator")
        if isinstance(locator, dict):
            locator = f"{locator.get('sheet')}!{locator.get('address')}"
        audit.append(["row", item.get("row_id"), _literal(locator or item.get("claim") or item.get("row_id")),
                      json.dumps(item, ensure_ascii=False, default=str),
                      json.dumps({key: item[key] for key in ("candidate", "rate_alternative", "delta", "reason")
                                  if key in item}, ensure_ascii=False, default=str),
                      "PENDING / UNCONFIRMED"])
    for item in metadata.get("reference_evidence", []):
        locator = item["locator"]
        audit.append(["reference_sheet_evidence", None,
                      f"{locator['sheet']}!{locator['address']}",
                      json.dumps(item, ensure_ascii=False, default=str),
                      "Imported literally; not used as approved calculation input",
                      item["status"]])
    for item in provenance:
        source_text = json.dumps(
            {key: item[key] for key in ("raw", "formula", "cached", "operands", "source_value", "unit")},
            ensure_ascii=False,
        )
        candidate_text = json.dumps(
            {key: item[key] for key in (
                "candidate", "difference", "reason", "profile", "branch", "rate", "rates",
                "rounding", "calculation",
            )}, ensure_ascii=False, default=str
        )
        audit.append(["field", item["row_id"], f"{item['locator']['sheet']}!{item['locator']['address']}",
                      source_text, candidate_text, item["approval"]])
    title_numbers = [int(value) for value in re.findall(r"(?<![0-9])[0-9]+(?![0-9])", str(metadata.get("title") or ""))]
    title_claim = title_numbers[0] if title_numbers else None
    title_difference = title_claim is not None and title_claim != len(rows)
    audit.append(["title_count", "workbook", "Chi_Tiet_Cong!A1",
                  f"title={metadata.get('title')!r}; numeric title claim={title_claim}; imported rows={len(rows)}; discrepancy={title_difference}",
                  "reconcile manually"])
    k2_header = str(metadata.get("headers", [None] * 13)[12] or "")
    k2_formulas = "; ".join(metadata.get("k2_adjustment_formulas", [])) or "no formula text found"
    audit.append(["K2 threshold", "profile", "Chi_Tiet_Cong!M5 / H4",
                  f"adjustment header M5={k2_header!r}; group header H4={metadata.get('group_header')!r}; "
                  f"source formula(s)={k2_formulas}; guide threshold >=8; conflict is unapproved",
                  "confirm current rule"])
    audit.append(["source claims", "PDF", "Nguon_Boc_Tach_* F:I", "Imported page/title/dimension/structural claims are not verified extraction", "pending human review"])
    audit.append(["approved totals", "all", "all routes", None, "NULL — no approvals"])
    audit.append(["preview", "all", "valid rows only", "Proposal preview is separate from approved totals", "DRAFT only"])
    _format_sheet(audit)
    if len(workbook.sheetnames) != 8:
        raise PipeOrderingError("internal draft sheet count is not eight")
    output.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with output.open("xb") as stream:
            created = True
            workbook.save(stream)
    except Exception:
        if created:
            output.unlink(missing_ok=True)
        raise
    finally:
        workbook.close()
    return {
        "status": "paused", "profile": profile, "profile_version": "1" if profile else None,
        "profile_rule_hash": _PROFILE_HASH if profile else None,
        "rows": len(rows), "valid_rows": sum(row["valid"] for row in rows),
        "included": [], "approved_totals": None,
        "preview": {route: {key: str(value) for key, value in totals.items()}
                    for route, totals in route_totals.items()},
        "reconciliation": issues, "step_evidence": all_steps,
        "field_provenance": provenance, "reference_evidence": metadata.get("reference_evidence", []),
        "reference_title_claim": metadata.get("title"),
        "source_sheet_names": metadata.get("sheet_names"),
        "source_hashes": {"reference_xlsx": reference_hash, "pdf": pdf_hash},
        "pdf_page_count_metadata_only": page_count,
    }


def build_ordering_draft(reference, source, xlsx, *, profile=None):
    """Read a reference XLSX and publish one new, unapproved DRAFT XLSX."""
    reference, source, output = map(lambda value: Path(value).resolve(), (reference, source, xlsx))
    if profile not in (None, PROFILE_ID):
        raise PipeOrderingError(f"unknown profile: {profile}")
    if reference.suffix.casefold() != ".xlsx" or source.suffix.casefold() != ".pdf" or output.suffix.casefold() != ".xlsx":
        raise PipeOrderingError("reference must be .xlsx, source .pdf and output .xlsx")
    if not reference.is_file() or not source.is_file():
        raise PipeOrderingError("reference XLSX and source PDF must exist")
    if output in (reference, source):
        raise PipeOrderingError("output must be distinct from the read-only sources")
    if output.exists():
        raise PipeOrderingError(f"output already exists: {output}")
    before_reference, before_pdf = sha256_file(reference), sha256_file(source)
    rows, claims, metadata = _read_reference(reference)
    if not any(row.get("row_id") for row in rows):
        raise PipeOrderingError("reference contains no populated detail rows")
    pdf_doc = pymupdf.open(source)
    try:
        page_count = pdf_doc.page_count
    finally:
        pdf_doc.close()
    # Recheck both immutable inputs before publication.
    if sha256_file(reference) != before_reference or sha256_file(source) != before_pdf:
        raise PipeOrderingError("source changed during import; refusing publication")
    data = _export(output, rows, claims, before_pdf, page_count, before_reference, str(source), profile, metadata)
    if sha256_file(reference) != before_reference or sha256_file(source) != before_pdf:
        output.unlink(missing_ok=True)
        raise PipeOrderingError("source changed during publication; draft removed")
    return data
