"""Local OCR, geometry, and source-evidence extraction for round-culvert PDFs."""

import hashlib
import json
import os
import platform
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pymupdf

from kcs_core import workspace as workspace_paths
from kcs_core.run import sha256_file

DPI = 240
MAX_PIXELS = 20_000_000
MAX_CACHE_BYTES = 24_000_000
EXTRACTOR_VERSION = "pipe-document-v1"
_STATION = re.compile(r"\bK(?:M)?\s*(\d{1,3})\s*[+\-]\s*(\d{1,3}(?:[.,]\d+)?)", re.I)
_NUMBER = r"(\d+(?:[.,]\d+)?)"
_UNIT = r"(MM|CM|M)\b"


class PipeDocumentError(ValueError):
    """Document/runtime failures that prevent a trustworthy extraction run."""

    def __init__(self, message):
        super().__init__(message)
        self.errors = [message]


def _json_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_json_bytes(value)).hexdigest()


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _create_engine():
    """Load only bundled model assets and force every ONNX session to CPU."""
    try:
        from importlib.metadata import version

        import rapidocr
        from rapidocr import RapidOCR
    except ImportError as exc:
        raise PipeDocumentError(f"installed RapidOCR runtime is unavailable: {exc}") from exc

    model_dir = Path(rapidocr.__file__).resolve().parent / "models"
    names = {
        "det": "PP-OCRv6_det_small.onnx",
        "rec": "PP-OCRv6_rec_small.onnx",
        "cls": "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    }
    paths = {key: model_dir / name for key, name in names.items()}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise PipeDocumentError("installed RapidOCR model asset(s) missing: " + ", ".join(missing))
    hashes = {names[key]: sha256_file(path) for key, path in paths.items()}
    params = {
        "Det.model_path": str(paths["det"]),
        "Rec.model_path": str(paths["rec"]),
        "Cls.model_path": str(paths["cls"]),
        "EngineConfig.onnxruntime.use_cuda": False,
        "Rec.rec_batch_num": 16,
    }
    try:
        engine = RapidOCR(params=params)
    except Exception as exc:
        raise PipeDocumentError(f"cannot initialize installed RapidOCR CPU sessions: {exc}") from exc
    providers = {}
    for key, attr in (("det", "text_det"), ("cls", "text_cls"), ("rec", "text_rec")):
        component = getattr(engine, attr, None)
        session = getattr(component, "session", None)
        runtime_session = getattr(session, "session", None)
        if runtime_session is None or not hasattr(runtime_session, "get_providers"):
            raise PipeDocumentError(f"cannot verify the installed RapidOCR {key} session provider")
        providers[key] = list(runtime_session.get_providers())
        if providers[key] != ["CPUExecutionProvider"]:
            raise PipeDocumentError(f"RapidOCR {key} session is not CPU-only: {providers[key]}")
    return engine, {
        "engine": "RapidOCR",
        "version": version("rapidocr"),
        "python_version": platform.python_version(),
        "pymupdf_version": pymupdf.VersionBind,
        "models": hashes,
        "providers": providers,
    }


def _matrix_values(matrix):
    return [str(Decimal(str(value))) for value in matrix]


def _point(point, matrix):
    mapped = pymupdf.Point(float(point[0]), float(point[1])) * matrix
    return [str(Decimal(str(mapped.x))), str(Decimal(str(mapped.y)))]


def _geometry(page, render_width, render_height):
    rect = page.rect
    return {
        "rotation": int(page.rotation),
        "mediabox": [str(Decimal(str(value))) for value in page.mediabox],
        "view_rect": [str(Decimal(str(value))) for value in rect],
        "rotation_matrix": _matrix_values(page.rotation_matrix),
        "derotation_matrix": _matrix_values(page.derotation_matrix),
        "render_px": [int(render_width), int(render_height)],
        "dpi": DPI,
    }


def _bbox(points):
    xs = [Decimal(str(point[0])) for point in points]
    ys = [Decimal(str(point[1])) for point in points]
    return [str(min(xs)), str(min(ys)), str(max(xs)), str(max(ys))]


def _tokens_from_result(result, geometry, original_page):
    texts = getattr(result, "txts", None) or []
    boxes = getattr(result, "boxes", None)
    scores = getattr(result, "scores", None)
    if hasattr(boxes, "tolist"):
        boxes = boxes.tolist()
    if hasattr(scores, "tolist"):
        scores = scores.tolist()
    if not isinstance(boxes, (list, tuple)) or len(boxes) != len(texts):
        raise ValueError("OCR result has no polygon for every recognized string")
    if scores is None:
        scores = [None] * len(texts)
    if len(scores) != len(texts):
        scores = [None] * len(texts)
    view = geometry["view_rect"]
    view_width = Decimal(view[2]) - Decimal(view[0])
    view_height = Decimal(view[3]) - Decimal(view[1])
    render_width, render_height = geometry["render_px"]
    tokens = []
    for index, (text, polygon) in enumerate(zip(texts, boxes)):
        if not isinstance(text, str) or not isinstance(polygon, (list, tuple)) or len(polygon) != 4:
            continue
        raw_px = [[float(point[0]), float(point[1])] for point in polygon]
        view_polygon = [
            [
                str(Decimal(str(point[0])) * view_width / Decimal(render_width)),
                str(Decimal(str(point[1])) * view_height / Decimal(render_height)),
            ]
            for point in raw_px
        ]
        # All four OCR polygon corners pass through the original page's derotation matrix.
        source_polygon = [
            _point(point, original_page.derotation_matrix) for point in view_polygon
        ]
        score = scores[index]
        if isinstance(score, (list, tuple)):
            score = score[0] if score else None
        tokens.append({
            "token_id": f"t{index + 1}",
            "text": text,
            "score": None if score is None else str(score),
            "bbox_px": _bbox(raw_px),
            "polygon_px": raw_px,
            "bbox_view": _bbox(view_polygon),
            "polygon_view": view_polygon,
            "bbox_source_unrotated_mediabox": _bbox(source_polygon),
            "polygon_source_unrotated_mediabox": source_polygon,
        })
    return tokens


def _cache_payload(path, source_hash, page_number, config_hash, geometry):
    try:
        if path.is_symlink() or path.stat().st_size > MAX_CACHE_BYTES:
            return None
        payload = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_pairs)
        checksum = payload.pop("cache_sha256", None)
        if checksum != _digest(payload):
            return None
        if (
            payload.get("source_sha256") != source_hash
            or payload.get("page") != page_number
            or payload.get("config_sha256") != config_hash
            or payload.get("source_geometry") != geometry
            or not isinstance(payload.get("tokens"), list)
        ):
            return None
        return payload
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError):
        return None


def _write_cache(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    complete = {**payload, "cache_sha256": _digest(payload)}
    temporary = path.with_name(path.name + f".{os.getpid()}.tmp")
    with temporary.open("x", encoding="utf-8") as stream:
        json.dump(complete, stream, ensure_ascii=False, separators=(",", ":"))
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _norm(text):
    text = str(text).replace("Đ", "D").replace("đ", "d").replace("×", "X")
    return " ".join(unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().upper().split())


def _station_values(text):
    values = []
    for match in _STATION.finditer(_norm(text)):
        offset = Decimal(match.group(2).replace(",", ".")).normalize()
        value = f"Km{int(match.group(1))}+{format(offset, 'f')}"
        if value not in values:
            values.append(value)
    return values


def _station(text):
    values = _station_values(text)
    return values[0] if values else None


def _route(text):
    value = _norm(text)
    if "DUONG NGANG" in value or re.search(r"-\s*DN\b", value):
        return "cross_route"
    if "DUONG GOM" in value or "NHANH" in value or re.search(r"-\s*DG\b", value):
        return "branch"
    if any(marker in value for marker in ("TUYEN CHINH", "TUYEN CAO TOC", "TUYN CHIN", "TUYEN CHIN")):
        return "main"
    return None


def _unit_value(number, unit, target):
    value = Decimal(number.replace(",", "."))
    unit = unit.upper()
    if target == "m":
        return value / Decimal(1000) if unit == "MM" else value / Decimal(100) if unit == "CM" else value
    if target == "count":
        return value
    raise ValueError("unsupported normalization target")


def _decimal_text(value):
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    return str(value)


def _candidate(field, value, raw, unit, token, page, rule):
    return {
        "field": field,
        "value": _decimal_text(value) if value is not None else None,
        "raw": raw,
        "unit": unit,
        "normalization_rule": rule,
        "page": page,
        "token_id": token["token_id"],
        "ocr_score": token.get("score"),
        "bbox_view": token["bbox_view"],
        "bbox_source_unrotated_mediabox": token["bbox_source_unrotated_mediabox"],
    }


def _page_skew(tokens):
    slopes = []
    for token in tokens:
        polygon = token.get("polygon_view", [])
        if len(polygon) != 4:
            continue
        dx = Decimal(str(polygon[1][0])) - Decimal(str(polygon[0][0]))
        if abs(dx) < Decimal("8"):
            continue
        slope = (Decimal(str(polygon[1][1])) - Decimal(str(polygon[0][1]))) / dx
        if abs(slope) <= Decimal("0.05"):
            slopes.append(slope)
    if not slopes:
        return Decimal(0)
    slopes.sort()
    middle = len(slopes) // 2
    return slopes[middle] if len(slopes) % 2 else (slopes[middle - 1] + slopes[middle]) / 2


def _aligned_y(token, slope):
    center_x, center_y = _token_center(token)
    return center_y - slope * center_x


def _row_groups(tokens, tolerance=Decimal("5.5")):
    slope = _page_skew(tokens)
    ordered = sorted(tokens, key=lambda token: _aligned_y(token, slope))
    groups = []
    for token in ordered:
        y = _aligned_y(token, slope)
        if not groups or abs(y - groups[-1]["y"]) > tolerance:
            groups.append({"y": y, "tokens": [token]})
        else:
            groups[-1]["tokens"].append(token)
            groups[-1]["y"] = sum(_aligned_y(item, slope) for item in groups[-1]["tokens"]) / len(groups[-1]["tokens"])
    for group in groups:
        group["tokens"].sort(key=lambda token: Decimal(token["bbox_view"][0]))
    return groups


def _token_center(token):
    box = token["bbox_view"]
    return (Decimal(box[0]) + Decimal(box[2])) / 2, (Decimal(box[1]) + Decimal(box[3])) / 2


def _material_rows(page):
    """Rebuild row/panel cells from table headers and their source geometry."""
    tokens = page.get("tokens", [])
    width, height = _page_size(page)
    normalized = {token["token_id"]: _norm(token["text"]) for token in tokens}
    slope = _page_skew(tokens)
    header_tokens = [
        token for token in tokens
        if Decimal(token["bbox_view"][3]) < height * Decimal("0.4")
        and any(marker in normalized[token["token_id"]] for marker in ("HANG MUC", "DON VI", "BON V", "CONG THUC", "CONG THC", "KHOI LUONG", "H LUU", "H. LUU", "T LUU", "T. LUU", "BUC TKKT", "BUOC TKKT"))
    ]
    if not any("HANG MUC" in normalized[token["token_id"]] for token in header_tokens) or not any(any(marker in normalized[token["token_id"]] for marker in ("CONG THUC", "CONG THC")) for token in header_tokens):
        return []
    formula_headers = [token for token in header_tokens if any(marker in normalized[token["token_id"]] for marker in ("CONG THUC", "CONG THC"))]
    centers = sorted(_token_center(token)[0] for token in formula_headers)
    panel_centers = []
    for center in centers:
        if not panel_centers or center - panel_centers[-1] > Decimal("80"):
            panel_centers.append(center)
        else:
            panel_centers[-1] = (panel_centers[-1] + center) / 2
    boundaries = [Decimal(0), *[(left + right) / 2 for left, right in zip(panel_centers, panel_centers[1:])], width]
    footers = []
    for token in tokens:
        x, y = _token_center(token)
        value = normalized[token["token_id"]]
        if x >= width * Decimal("0.6") and y >= height * Decimal("0.65") and any(marker in value for marker in ("BAN VE SO", "BANG KHOI LUONG CONG TRON", "TY LE BAN VE")):
            footers.append(_aligned_y(token, slope))
    table_end = min(footers) if footers else height
    result = []
    for panel_index, (left, right) in enumerate(zip(boundaries, boundaries[1:]), 1):
        panel = [token for token in tokens if left <= _token_center(token)[0] < right]
        panel_headers = [token for token in header_tokens if token in panel]
        label_headers = [token for token in panel_headers if "HANG MUC" in normalized[token["token_id"]]]
        formula_header = next((token for token in panel_headers if any(marker in normalized[token["token_id"]] for marker in ("CONG THUC", "CONG THC"))), None)
        unit_header = next((token for token in panel_headers if "DON VI" in normalized[token["token_id"]] or "BON V" in normalized[token["token_id"]]), None)
        if not label_headers or formula_header is None:
            continue
        label_x = sum((_token_center(token)[0] for token in label_headers), Decimal(0)) / len(label_headers)
        unit_x = _token_center(unit_header)[0] if unit_header else (label_x + _token_center(formula_header)[0]) / 2
        label_right = (label_x + unit_x) / 2
        formula_x = _token_center(formula_header)[0]
        table_start = max(_aligned_y(token, slope) for token in panel_headers if token in label_headers or token is unit_header or token is formula_header)
        column_headers = {}
        for token in panel_headers:
            value = " ".join(normalized[token["token_id"]].replace(".", " ").split())
            compact = value.replace(" ", "")
            if compact.startswith("H") and "LUU" in compact:
                column_headers["HL"] = _token_center(token)[0]
            elif compact.startswith("T") and "LUU" in compact:
                column_headers["TL"] = _token_center(token)[0]
            elif "BUC TKKT" in value or "BUOC TKKT" in value:
                column_headers["final"] = _token_center(token)[0]
        if "final" not in column_headers:
            final_header = next((token for token in panel_headers if "KHOI LUONG" in normalized[token["token_id"]] and _token_center(token)[0] > formula_x), None)
            if final_header:
                column_headers["final"] = _token_center(final_header)[0]
        row_labels = [
            token for token in panel
            if _token_center(token)[0] < label_right
            and _aligned_y(token, slope) > table_start + Decimal("3")
            and _aligned_y(token, slope) < table_end
            and re.search(r"[A-Z]", normalized[token["token_id"]])
            and normalized[token["token_id"]] not in {"TT", "STT"}
        ]
        label_groups = _row_groups(row_labels, tolerance=Decimal("4.5"))
        label_groups = [group for group in label_groups if any(re.search(r"[A-Z]", normalized[token["token_id"]]) for token in group["tokens"])]
        row_centers = [group["y"] for group in label_groups]
        parent_label = None
        for index, label_group in enumerate(label_groups):
            label_group["y"] = row_centers[index]
            center_y = row_centers[index]
            lower = table_start if index == 0 else (row_centers[index - 1] + center_y) / 2
            upper = table_end if index == len(label_groups) - 1 else (center_y + row_centers[index + 1]) / 2
            row_tokens = list(label_group["tokens"])
            unit_tokens = [token for token in panel if unit_x - Decimal("24") <= _token_center(token)[0] < formula_x - Decimal("12") and lower <= _aligned_y(token, slope) < upper]
            row_tokens.extend(unit_tokens)
            quantities = {name: [] for name in column_headers}
            numeric_or_dash = []
            for token in panel:
                x, _ = _token_center(token)
                y = _aligned_y(token, slope)
                if x <= formula_x or y < lower - Decimal("2") or y >= upper + Decimal("2") or y >= table_end:
                    continue
                raw = token["text"].strip()
                value = raw.replace(",", ".")
                if raw in {"-", "–", "—"} or re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value):
                    numeric_or_dash.append(token)
            ordered_columns = sorted(column_headers.items(), key=lambda item: item[1])
            if ordered_columns:
                for token in numeric_or_dash:
                    x, _ = _token_center(token)
                    nearest = min(ordered_columns, key=lambda item: abs(item[1] - x))[0]
                    quantities[nearest].append(token)
                    row_tokens.append(token)
            formula_tokens = [
                token for token in panel
                if unit_x + Decimal("4") <= _token_center(token)[0] < (min(column_headers.values()) if column_headers else right)
                and abs(_aligned_y(token, slope) - center_y) <= Decimal("18")
                and (token["text"].strip().startswith("=") or normalized[token["token_id"]].startswith(("HL=", "TL=")))
            ]
            row_tokens.extend(formula_tokens)
            row_tokens = list({token["token_id"]: token for token in row_tokens}.values())
            label_text = " ".join(token["text"].strip() for token in label_group["tokens"])
            if re.match(r"^(?:[IVX]+|\d+)\b", _norm(label_text)):
                parent_label = label_text
            unit = next((normalized[token["token_id"]] for token in unit_tokens if normalized[token["token_id"]] in {"M", "M2", "M3", "KG", "ONG", "KHOI", "MOI"}), None)
            formulas = []
            for token in formula_tokens:
                raw_formula = token["text"].strip()
                try:
                    from kcs_core.pipe_ordering import _formula_decimal
                    value = _formula_decimal(raw_formula)
                    formulas.append({"raw": raw_formula, "preview": str(value), "token_id": token["token_id"], "status": "preview_unrounded"})
                except (ArithmeticError, SyntaxError, TypeError, ValueError, InvalidOperation) as exc:
                    formulas.append({"raw": raw_formula, "preview": None, "token_id": token["token_id"], "status": f"unsupported_or_invalid: {type(exc).__name__}"})
            quantity_cells = {}
            for name, cells in quantities.items():
                quantity_cells[name] = [
                    {"raw": token["text"].strip(), "value": None if token["text"].strip() in {"-", "–", "—"} else _decimal_text(Decimal(token["text"].strip().replace(",", "."))), "state": "printed_dash" if token["text"].strip() in {"-", "–", "—"} else "printed_zero" if Decimal(token["text"].strip().replace(",", ".")) == 0 else "printed_quantity", "token_id": token["token_id"], "bbox_view": token["bbox_view"], "bbox_source_unrotated_mediabox": token["bbox_source_unrotated_mediabox"]}
                    for token in cells
                ]
            final_cells = quantity_cells.get("final", [])
            reported = next((cell["value"] for cell in reversed(final_cells) if cell["value"] is not None), None)
            if not column_headers.get("final") and len(numeric_or_dash) == 1:
                cell = numeric_or_dash[0]
                raw = cell["text"].strip()
                reported = None if raw in {"-", "–", "—"} else _decimal_text(Decimal(raw.replace(",", ".")))
                quantity_cells["reported_single_column"] = [{"raw": raw, "value": reported, "state": "printed_dash" if reported is None else "printed_zero" if Decimal(reported) == 0 else "printed_quantity", "token_id": cell["token_id"], "bbox_view": cell["bbox_view"], "bbox_source_unrotated_mediabox": cell["bbox_source_unrotated_mediabox"]}]
            state = "source_reported" if reported is not None else "printed_dash" if any(cell["state"] == "printed_dash" for values in quantity_cells.values() for cell in values) else "blank_or_unreadable"
            row_bbox = _bbox(
                [[Decimal(token["bbox_view"][0]), Decimal(token["bbox_view"][1])] for token in row_tokens]
                + [[Decimal(token["bbox_view"][2]), Decimal(token["bbox_view"][3])] for token in row_tokens]
            )
            result.append({
                "page": page["page"], "panel": panel_index, "row": index + 1,
                "component": label_text, "parent_component": parent_label, "indent": str(min(Decimal(token["bbox_view"][0]) for token in label_group["tokens"])),
                "unit": unit, "formula_raw": " | ".join(item["raw"] for item in formulas) or None,
                "formula_cells": formulas, "quantity_cells": quantity_cells,
                "reported_quantity": reported, "cell_state": state,
                "row_bbox_view": row_bbox, "token_ids": [token["token_id"] for token in row_tokens],
                "status": state,
            })
    return result


def _table_field_candidates(row):
    component = _norm(row.get("component", ""))
    value = row.get("reported_quantity")
    if value is None:
        return []
    if "CHIEU DAI ONG CONG" in component or "SO DOT CONG" in component:
        field, unit, rule = "design_segment_count", "segments", "printed final quantity in the labelled longitudinal segment-count row"
    elif "ONG CONG" in component and "CHIEU DAI" not in component:
        field, unit, rule = "pipe_count", "pipes", "printed final quantity in the explicit pipe-count row"
    elif re.search(r"KHOI\s*DO\s*K1\b|KHOI\s*K1\b", component):
        field, unit, rule = "k1_count", "supports", "printed final quantity in the explicit K1 support row"
    elif re.search(r"KHOI\s*DO\s*K2\b|KHOI\s*K2\b", component):
        field, unit, rule = "k2_count", "supports", "printed final quantity in the explicit K2 support row"
    else:
        return []
    cell = next((item for item in reversed(row.get("quantity_cells", {}).get("final", [])) if item.get("value") is not None), None)
    if cell is None:
        cell = next((item for item in row.get("quantity_cells", {}).get("reported_single_column", []) if item.get("value") is not None), None)
    if cell is None:
        return []
    return [{
        "field": field, "value": cell["value"], "raw": f"{row.get('component', '')} | {cell['raw']}",
        "unit": unit, "normalization_rule": rule, "page": row["page"],
        "token_id": cell["token_id"], "bbox_view": cell["bbox_view"],
        "bbox_source_unrotated_mediabox": cell.get("bbox_source_unrotated_mediabox"), "row_bbox_view": row["row_bbox_view"],
        "count_scope": "per_opening_candidate" if field == "design_segment_count" else None,
    }]


def _round_marker(text):
    value = _norm(text)
    return bool(re.search(r"\bC.?NG TRON\b|\bONG CONG\b", value))


def _page_size(page):
    rect = (page.get("geometry") or {}).get("view_rect", ["0", "0", "0", "0"])
    return Decimal(rect[2]) - Decimal(rect[0]), Decimal(rect[3]) - Decimal(rect[1])


def _centered_heading(page):
    width, height = _page_size(page)
    if not width or not height:
        return None
    tokens = []
    for token in page.get("tokens", []):
        x0, y0, x1, y1 = map(Decimal, token["bbox_view"])
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        if width * Decimal("0.18") <= x <= width * Decimal("0.82") and height * Decimal("0.2") <= y <= height * Decimal("0.8"):
            tokens.append(token)
    tokens.sort(key=lambda item: (Decimal(item["bbox_view"][1]), Decimal(item["bbox_view"][0])))
    return " ".join(token["text"] for token in tokens)


def _cover_identity(page):
    width, height = _page_size(page)
    for token in page.get("tokens", []):
        text = token["text"]
        norm = _norm(text)
        x0, y0, x1, y1 = map(Decimal, token["bbox_view"])
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        if (
            width * Decimal("0.2") <= x <= width * Decimal("0.8")
            and height * Decimal("0.2") <= y <= height * Decimal("0.8")
            and _round_marker(text)
            and _station(text)
            and re.search(r"\bD\s*\d+(?:[.,]\d+)?\s*M\b", norm)
            and not any(marker in norm for marker in ("KHOI LUONG", "CHI TIET", "THUYET MINH"))
        ):
            return token
    return None


def _drawing_id_text(page):
    width, height = _page_size(page)
    matches = []
    for token in page.get("tokens", []):
        x0, y0, x1, y1 = map(Decimal, token["bbox_view"])
        norm = _norm(token["text"])
        if x0 >= width * Decimal("0.72") and y0 >= height * Decimal("0.78") and re.search(r"\b(?:2)?D\s*\d{2,3}\s*-\s*KM", norm):
            matches.append(token["text"])
    return " | ".join(matches)


def _page_identity(page):
    width, height = _page_size(page)
    text = " ".join(token["text"] for token in page.get("tokens", []))
    heading_claims = []
    for token in page.get("tokens", []):
        norm = _norm(token["text"])
        y0, y1 = Decimal(token["bbox_view"][1]), Decimal(token["bbox_view"][3])
        if y1 <= height * Decimal("0.3") and _station(token["text"]) and _round_marker(norm):
            heading_claims.append(token)
    drawing_text = _drawing_id_text(page)
    cover = _cover_identity(page)
    heading_stations = {value for token in heading_claims for value in _station_values(token["text"])}
    if cover:
        heading_stations.update(_station_values(cover["text"]))
    drawing_stations = set(_station_values(drawing_text))
    stations = heading_stations | drawing_stations
    station = next(iter(heading_stations)) if len(heading_stations) == 1 else next(iter(drawing_stations)) if not heading_stations and len(drawing_stations) == 1 else None
    route_tokens = [
        token for token in page.get("tokens", [])
        if _route(token["text"]) and any(marker in _norm(token["text"]) for marker in ("DUONG GOM", "NHANH", "-DG", "DUONG NGANG", "-DN", "TUYEN CHINH", "TUYN CHIN"))
    ]
    route_claims = {_route(token["text"]) for token in route_tokens if _route(token["text"])}
    drawing_route = _route(drawing_text)
    if drawing_route:
        route_claims.add(drawing_route)
    route = next(iter(route_claims)) if len(route_claims) == 1 else None
    norm = _norm(text)
    class_text = " ".join([norm, _norm(_centered_heading(page) or "")])
    drainage_class = "superelevation" if "SIEU CAO" in class_text else "round" if _round_marker(class_text) else None
    page["identity_claims"] = {
        "heading_stations": sorted(heading_stations),
        "drawing_stations": sorted(drawing_stations),
        "station_candidates": sorted(stations),
        "route_candidates": sorted(route_claims),
        "drawing_id": drawing_text or None,
        "status": "identity_conflict" if len(stations) > 1 or len(route_claims) > 1 else "explicit" if station or route else "unresolved",
    }
    return station, route, drainage_class, text


def _schedule_rows(page, default_route=None, default_class="round"):
    """Read only multi-row schedules with explicit chainage and dimension headers."""
    page_text = _norm(" ".join(token["text"] for token in page["tokens"]))
    if "LY TRINH" not in page_text or "KICH THUOC" not in page_text or "BANG THONG KE" not in page_text:
        return []
    page_route = _route(page_text) or default_route
    dimension_headers = [token for token in page["tokens"] if "KICH THUOC" in _norm(token["text"])]
    rows = []
    for group in _row_groups(page["tokens"]):
        raw_parts = [token["text"] for token in group["tokens"]]
        raw = " | ".join(raw_parts)
        normalized = _norm(" ".join(raw_parts))
        station = _station(raw)
        if not station or not (_round_marker(normalized) or re.search(r"\bTRON\b", normalized) or "SIEU CAO" in normalized):
            continue
        dimension = re.search(r"(\d+)\s*[X×]\s*(\d+(?:[.,]\d+)?)(?:\s*(MM|CM|M)\b)?", normalized)
        if dimension is None:
            continue
        multiplier = int(dimension.group(1))
        dimension_text = dimension.group(0)
        dimension_token = next(
            (token for token in group["tokens"] if _norm(dimension_text) in _norm(token["text"])),
            group["tokens"][0],
        )
        dimension_unit = dimension.group(3).lower() if dimension.lastindex and dimension.lastindex >= 3 and dimension.group(3) else None
        dimension_unit_token = next(
            (token for token in group["tokens"] if _norm(token["text"]) in {"M", "CM", "MM"}),
            None,
        )
        if dimension_unit is None and dimension_unit_token is not None:
            dimension_unit = _norm(dimension_unit_token["text"]).lower()
        if dimension_unit is None:
            header_center = [
                (Decimal(token["bbox_view"][0]) + Decimal(token["bbox_view"][2])) / 2
                for token in dimension_headers
            ]
            for token in page["tokens"]:
                if _norm(token["text"]) not in {"M", "CM", "MM"}:
                    continue
                unit_center = (Decimal(token["bbox_view"][0]) + Decimal(token["bbox_view"][2])) / 2
                if any(abs(unit_center - center) <= Decimal("12") for center in header_center):
                    dimension_unit = _norm(token["text"]).lower()
                    dimension_unit_token = token
                    break
        diameter_value = (
            _unit_value(dimension.group(2), dimension_unit.upper(), "m")
            if dimension_unit else None
        )
        diameter_evidence = _candidate(
            "inner_diameter_m", diameter_value, raw, dimension_unit, dimension_token,
            page["page"], f"schedule cell with explicit {dimension_unit} unit in same row/header scope" if dimension_unit else "schedule size text retained; unit not explicit",
        )
        row_box = _bbox(
            [[Decimal(token["bbox_view"][0]), Decimal(token["bbox_view"][1])] for token in group["tokens"]]
            + [[Decimal(token["bbox_view"][2]), Decimal(token["bbox_view"][3])] for token in group["tokens"]]
        )
        count_evidence = {
            "field": "openings",
            "value": str(multiplier),
            "raw": raw,
            "unit": "openings",
            "normalization_rule": "explicit schedule multiplier in the same spatial row",
            "page": page["page"],
            "token_ids": [token["token_id"] for token in group["tokens"]],
            "bbox_view": row_box,
            "bbox_source_unrotated_mediabox": _bbox(
                [[Decimal(token["bbox_source_unrotated_mediabox"][0]), Decimal(token["bbox_source_unrotated_mediabox"][1])] for token in group["tokens"]]
                + [[Decimal(token["bbox_source_unrotated_mediabox"][2]), Decimal(token["bbox_source_unrotated_mediabox"][3])] for token in group["tokens"]]
            ),
        }
        super_class = "superelevation" if "SIEU CAO" in normalized else default_class
        row_route = _route(normalized) or page_route
        rows.append({
            "station": station,
            "route": row_route,
            "drainage_class": super_class,
            "openings": multiplier,
            "dimension_raw": dimension_text,
            "dimension_unit": dimension_unit,
            "diameter_m": _decimal_text(diameter_value) if diameter_value is not None else None,
            "diameter_evidence": diameter_evidence,
            "dimension_unit_evidence": {
                "page": page["page"],
                "raw": dimension_unit_token["text"],
                "token_id": dimension_unit_token["token_id"],
                "bbox_view": dimension_unit_token["bbox_view"],
                "scope": "same-row unit" if dimension_unit_token in group["tokens"] else "dimension column header",
            } if dimension_unit_token else None,
            "raw_row": raw,
            "page": page["page"],
            "bbox_view": row_box,
            "token_ids": [token["token_id"] for token in group["tokens"]],
            "opening_evidence": count_evidence,
            "instance_key": (station, row_route or "unknown", super_class),
            "status": "schedule_candidate",
        })
    return rows if len(rows) >= 2 else []


def _collect_fields(page, station, route, super_class):
    candidates = {name: [] for name in (
        "inner_diameter_m", "wall_thickness_m", "segment_length_m", "culvert_length_m",
        "openings", "design_segment_count", "pipe_count", "k1_count", "k2_count",
    )}
    page_text = _norm(" ".join(token["text"] for token in page["tokens"]))
    per_opening_count = any(marker in page_text for marker in ("CONG DON", "CONG DOI", "MOI CUA"))
    for token in page["tokens"]:
        raw = token["text"]
        text = _norm(raw)
        diameter_scope = any(marker in text for marker in ("DK", "KHAU DO", "DUONG KINH")) or (_round_marker(text) and _station(text))
        if diameter_scope:
            for match in re.finditer(rf"(?:D\s*K\s*=?\s*|\bD\s*){_NUMBER}\s*{_UNIT}", text):
                number, unit = match.group(1), match.group(2)
                value = _unit_value(number, unit, "m")
                candidates["inner_diameter_m"].append(_candidate("inner_diameter_m", value, raw, unit.lower(), token, page["page"], f"explicit labelled {unit.lower()} normalized to m"))
        if diameter_scope or "THAN CONG" in text:
            for match in re.finditer(rf"\bDAY\s*=?\s*{_NUMBER}\s*{_UNIT}", text):
                number, unit = match.group(1), match.group(2)
                value = _unit_value(number, unit, "m")
                candidates["wall_thickness_m"].append(_candidate("wall_thickness_m", value, raw, unit.lower(), token, page["page"], f"explicit barrel thickness in {unit.lower()} normalized to m"))
        if "DOT" in text:
            for match in re.finditer(rf"DOT\s*=?\s*{_NUMBER}\s*{_UNIT}", text):
                number, unit = match.group(1), match.group(2)
                value = _unit_value(number, unit, "m")
                candidates["segment_length_m"].append(_candidate("segment_length_m", value, raw, unit.lower(), token, page["page"], f"explicit segment length in {unit.lower()} normalized to m"))
        if "ONG CONG" in text:
            match = re.search(rf"(?:DAI|CHIEU DAI)\s*=?\s*{_NUMBER}\s*{_UNIT}", text)
            if match:
                number, unit = match.group(1), match.group(2)
                value = _unit_value(number, unit, "m")
                candidates["segment_length_m"].append(_candidate("segment_length_m", value, raw, unit.lower(), token, page["page"], f"explicit pipe segment length in {unit.lower()} normalized to m"))
            count = re.search(r"(?:SU DUNG|SO LUONG)[^0-9]{0,24}(\d+)\s*ONG CONG", text)
            if count:
                candidates["pipe_count"].append(_candidate("pipe_count", Decimal(count.group(1)), raw, "pipes", token, page["page"], "explicit total pipe count in a construction note"))
        if "CHIEU DAI CONG" in text or "CHIEU DAI TUYEN" in text:
            for match in re.finditer(rf"(?:CONG|TUYEN)[^0-9]{{0,18}}{_NUMBER}\s*{_UNIT}", text):
                number, unit = match.group(1), match.group(2)
                value = _unit_value(number, unit, "m")
                candidates["culvert_length_m"].append(_candidate("culvert_length_m", value, raw, unit.lower(), token, page["page"], f"explicit culvert length in {unit.lower()} normalized to m"))
        opening = re.search(r"(?:^|\b)(\d+)\s*[X×]?\s*D\s*\d+(?:[.,]\d+)?\s*M\b", text)
        if opening and int(opening.group(1)) > 1:
            candidates["openings"].append(_candidate("openings", int(opening.group(1)), raw, "openings", token, page["page"], "explicit opening multiplier in drawing title"))
        elif "CONG DOI" in text:
            candidates["openings"].append(_candidate("openings", 2, raw, "openings", token, page["page"], "explicit 'cống đôi' label"))
        elif "CONG DON" in text:
            candidates["openings"].append(_candidate("openings", 1, raw, "openings", token, page["page"], "explicit 'cống đơn' label"))
    for group in _row_groups(page["tokens"]):
        normalized = " ".join(_norm(token["text"]) for token in group["tokens"])
        formula_token = next((token for token in group["tokens"] if token["text"].strip().startswith("=")), None)
        if formula_token and ("CHIEU DAI ONG CONG" in normalized or "SO DOT CONG" in normalized):
            count_formula = formula_token["text"].replace("°", "*")
            match = re.search(r"=\s*(\d+)\s*[*×]\s*(\d+(?:[.,]\d+)?)", count_formula)
            if match:
                segments, multiplier = Decimal(match.group(1)), Decimal(match.group(2).replace(",", "."))
                scope = "per_opening" if per_opening_count or any(item["value"] == _decimal_text(multiplier) for item in candidates["openings"]) else "unspecified"
                item = _candidate("design_segment_count", segments, formula_token["text"], "segments", formula_token, page["page"], "first factor in the explicitly labelled pipe-length expression")
                item.update(count_scope=scope, formula_raw=formula_token["text"], expression_multiplier=_decimal_text(multiplier))
                candidates["design_segment_count"].append(item)
        for field, markers in (("k1_count", ("K1",)), ("k2_count", ("K2",))):
            if any(marker in normalized for marker in markers):
                for token in group["tokens"]:
                    raw = token["text"].strip()
                    match = re.fullmatch(r"=\s*(\d+)\s*[*×]\s*(?:1(?:\.0*)?)", raw)
                    if match:
                        candidates[field].append(_candidate(field, Decimal(match.group(1)), raw, "supports", token, page["page"], "explicit count factor in labelled support row"))
    fields = {}
    for name, values in candidates.items():
        unique = {item["value"] for item in values}
        if not values:
            fields[name] = {"value": None, "reason": "no_explicit_source_value", "candidates": []}
        elif len(unique) == 1:
            fields[name] = {"value": next(iter(unique)), "reason": None, "candidates": values}
        else:
            fields[name] = {"value": None, "reason": "conflicting_source_values", "candidates": values}
    return fields


def _classify(text, has_station, *, schedule=False, cover=False, divider=None, ditch=False):
    norm = _norm(text)
    if ditch:
        return "ditch_appendix", "active source divider identifies ditch/profile appendix"
    if divider:
        return "section_divider", f"centered source section heading: {divider}"
    if cover:
        return "round_culvert_cover", "centered culvert cover title with station and size"
    if ("DU AN" in norm or "PPP" in norm) and ("CAO TOC" in norm or "THIET KE" in norm):
        return "project_cover", "project-wide cover/scope page, not a single culvert asset"
    if "CONG HOP" in norm or "CONG HCN" in norm or "KHUNG" in norm:
        return "non_round_drainage", "explicit box/frame drainage label"
    if schedule:
        return "schedule", "stationed culvert rows under route and dimension headers"
    if _round_marker(norm):
        return ("round_culvert_detail", "round-culvert title/header or drawing identifier") if has_station else ("round_culvert_general", "round-culvert text without a single station")
    if "MUC LUC" in norm or "DANH MUC" in norm or "BANG KY HIEU" in norm:
        return "index_or_legend", "index or drawing legend heading"
    if any(marker in norm for marker in ("MAT CAT", "CAT NGANG", "CAU TAO", "CHI TIET")):
        return "common_or_section_detail", "cross-section/detail heading without a round-culvert identity"
    if any(marker in norm for marker in ("PHU LUC", "THUYET MINH", "GHI CHU CHUNG")):
        return "appendix_or_notes", "appendix/general-note heading"
    return "unknown", "no recognized source classification anchor"


def _section_marker(page):
    tokens = page.get("tokens", [])
    if len(tokens) > 6:
        return None
    heading = _norm(_centered_heading(page) or "")
    if _station_values(heading):
        return None
    if "RANH GIUA" in heading and "RANH CHAN" in heading and "CAI MUONG" in heading:
        return {"family": "ditch", "route": None, "drainage_class": None, "heading": heading}
    if not _round_marker(heading):
        return None
    drainage_class = "superelevation" if "SIEU CAO" in heading else "round"
    route = _route(heading) or ("main" if drainage_class == "superelevation" else None)
    return {"family": "culvert", "route": route, "drainage_class": drainage_class, "heading": heading}


def _has_material_table(text):
    norm = _norm(text)
    return "HANG MUC" in norm and "CONG THUC" in norm and "KHOI LUONG" in norm


def _safe_page_tokens(page_record):
    return [token for token in page_record.get("tokens", []) if isinstance(token, dict) and isinstance(token.get("text"), str)]


def extract_document(source: Path, cache: Path, evidence: Path) -> dict:
    """Stream all pages, resume only checksum-verified OCR cache entries, and parse spatial evidence."""
    source, cache, evidence = Path(source), Path(cache), Path(evidence)
    source_hash = sha256_file(source)
    engine, runtime = _create_engine()
    config = {"extractor": EXTRACTOR_VERSION, "dpi": DPI, "max_pixels": MAX_PIXELS, "runtime": runtime}
    config_hash = _digest(config)
    cache_base = cache / _digest({"source_sha256": source_hash, "config_sha256": config_hash})
    if cache.exists() and workspace_paths._reparse(cache):
        raise PipeDocumentError(f"cache root is a link or junction: {cache}")
    current = cache
    for part in cache_base.relative_to(cache).parts:
        current = current / part
        if os.path.lexists(current) and workspace_paths._reparse(current):
            raise PipeDocumentError(f"cache contains a link or junction: {current}")
    cache_base.mkdir(parents=True, exist_ok=True)
    pages = []
    processed_pages = []
    cache_hits = 0
    failures = []
    doc = pymupdf.open(source)
    try:
        page_count = len(doc)
        for index in range(page_count):
            original = doc.load_page(index)
            source_rotation = int(original.rotation)
            source_geometry = {
                "rotation": source_rotation,
                "mediabox": [str(Decimal(str(value))) for value in original.mediabox],
                "view_rect": [str(Decimal(str(value))) for value in original.rect],
                "rotation_matrix": _matrix_values(original.rotation_matrix),
                "derotation_matrix": _matrix_values(original.derotation_matrix),
            }
            page_number = index + 1
            cache_file = cache_base / f"page-{page_number:04d}.json"
            cached = _cache_payload(cache_file, source_hash, page_number, config_hash, source_geometry)
            checkpoint_dirty = cached is None
            if cached is not None:
                page_record = cached
                cache_hits += 1
            else:
                try:
                    with pymupdf.open() as normalized_doc:
                        normalized_doc.insert_pdf(doc, from_page=index, to_page=index)
                        normalized_page = normalized_doc[0]
                        normalized_page.remove_rotation()
                        pix = normalized_page.get_pixmap(dpi=DPI, alpha=False)
                        pixels = int(pix.width) * int(pix.height)
                        if pixels > MAX_PIXELS:
                            raise ValueError(f"render uses {pixels} pixels, above per-render budget {MAX_PIXELS}")
                        import numpy as np
                        image = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3][:, :, ::-1].copy()
                        geometry = _geometry(normalized_page, pix.width, pix.height)
                        result = engine(image)
                        tokens = _tokens_from_result(result, geometry, original)
                        page_record = {
                            "source_sha256": source_hash,
                            "config_sha256": config_hash,
                            "page": page_number,
                            "source_geometry": source_geometry,
                            "geometry": geometry,
                            "tokens": tokens,
                            "ocr_status": "complete",
                        }
                        del image, pix, result
                    _write_cache(cache_file, page_record)
                except Exception as exc:
                    failures.append({"page": page_number, "reason": f"ocr_or_render_failed: {type(exc).__name__}: {exc}"})
                    page_record = {
                        "source_sha256": source_hash,
                        "config_sha256": config_hash,
                        "page": page_number,
                        "source_geometry": source_geometry,
                        "geometry": None,
                        "tokens": [],
                        "ocr_status": "failed",
                    }
            page_record["group_id"] = None
            pages.append(page_record)
            processed_pages.append(page_number)
            if checkpoint_dirty:
                cache_hashes = {
                    str(number): sha256_file(cache_base / f"page-{number:04d}.json")
                    for number in processed_pages
                    if (cache_base / f"page-{number:04d}.json").is_file()
                }
                _write_cache(cache_base / "checkpoint.json", {
                    "source_sha256": source_hash,
                    "config_sha256": config_hash,
                    "processed_pages": processed_pages,
                    "completed_page_hashes": cache_hashes,
                    "failed_pages": [item["page"] for item in failures],
                })
    finally:
        doc.close()

    section_context = None
    packet_context = None
    for page in pages:
        text = " ".join(token["text"] for token in _safe_page_tokens(page))
        page["schedule_rows"] = []
        page["linked_instances"] = []
        if page["ocr_status"] != "complete":
            page.update({"class": "failed", "classification_reason": "OCR/render failed", "station": None, "route": None, "drainage_class": None, "packet_id": None})
            continue
        marker = _section_marker(page)
        if marker:
            section_context = marker
            packet_context = None
            page.update({"class": "section_divider", "classification_reason": marker["heading"], "station": None, "route": marker["route"], "drainage_class": marker["drainage_class"], "packet_id": None, "section_context": marker})
            continue
        if section_context and section_context["family"] == "ditch":
            page.update({"class": "ditch_appendix", "classification_reason": "active ditch/profile section; culvert-like labels are incidental", "station": None, "route": None, "drainage_class": None, "packet_id": None, "section_context": section_context})
            continue
        station, route, drainage_class, _ = _page_identity(page)
        claims = page["identity_claims"]
        heading_stations = claims["heading_stations"]
        drawing_stations = claims["drawing_stations"]
        cover = _cover_identity(page)
        if cover:
            station = _station(cover["text"])
            route = _route(cover["text"]) or (section_context or {}).get("route")
            drainage_class = "superelevation" if "SIEU CAO" in _norm(cover["text"]) else (section_context or {}).get("drainage_class") or "round"
            packet_context = {
                "packet_id": f"packet-p{page['page']:04d}",
                "cover_page": page["page"],
                "station": station,
                "route": route,
                "route_explicit": _route(cover["text"]) is not None,
                "drainage_class": drainage_class,
                "diameter_title": cover["text"],
            }
            page.update({"class": "round_culvert_cover", "classification_reason": "centered asset cover; starts a source-derived drawing packet", "station": station, "route": route, "drainage_class": drainage_class, "packet_id": packet_context["packet_id"], "section_context": section_context})
            continue
        if route is None and not claims["route_candidates"]:
            route = (packet_context or {}).get("route") or (section_context or {}).get("route")
        if station is None and packet_context and (_round_marker(text) or _has_material_table(text)):
            station = packet_context["station"]
        if drainage_class == "round" and packet_context and packet_context["drainage_class"] == "superelevation":
            drainage_class = "superelevation"
        if drainage_class is None:
            drainage_class = (packet_context or section_context or {}).get("drainage_class")
        page["packet_id"] = packet_context["packet_id"] if packet_context else None
        page["section_context"] = section_context
        route_is_explicit = len(claims["route_candidates"]) == 1
        if len(claims["station_candidates"]) > 1:
            page["identity_status"] = "conflicting_title_and_drawing_id"
        elif len(claims["route_candidates"]) > 1:
            page["identity_status"] = "ambiguous_route"
            page["candidate_routes"] = claims["route_candidates"]
        elif packet_context and packet_context.get("route_explicit") and route_is_explicit and route != packet_context["route"]:
            page["identity_status"] = "packet_route_conflict"
            page["candidate_routes"] = [packet_context["route"], route]
        elif heading_stations and drawing_stations and set(heading_stations) != set(drawing_stations):
            page["identity_status"] = "station_alias_conflict"
        elif packet_context and packet_context.get("route_explicit") and route == packet_context["route"] and station and packet_context["station"] and station != packet_context["station"]:
            page["identity_status"] = "packet_station_alias_conflict"
            page["packet_station_candidates"] = [packet_context["station"], station]
        else:
            page["identity_status"] = "explicit_or_packet_linked" if station and route else "identity_unresolved"
        schedule = _schedule_rows(page, route or (section_context or {}).get("route"), drainage_class or "round")
        if schedule:
            page.update({"class": "schedule", "classification_reason": "LY TRINH/KICH THUOC headers bind multiple culvert rows", "station": None, "route": route, "drainage_class": drainage_class, "schedule_rows": schedule})
        elif section_context and section_context["family"] == "culvert" and (_round_marker(text) or packet_context) and station:
            page.update({"class": "round_culvert_detail", "classification_reason": "round-culvert detail linked to source divider/cover packet", "station": station, "route": route, "drainage_class": drainage_class})
        else:
            classification = _classify(text, bool(station), cover=False)
            page["class"], page["classification_reason"] = classification
            page["station"], page["route"], page["drainage_class"] = station, route, drainage_class
    schedule_rows = [row for page in pages for row in page.get("schedule_rows", [])]
    proposals = {}
    page_fields = {}
    for page in pages:
        station, route, drainage_class = page.get("station"), page.get("route"), page.get("drainage_class")
        if not station or page["ocr_status"] != "complete" or page["class"] != "round_culvert_detail":
            continue
        text = " ".join(token["text"] for token in page["tokens"])
        has_table = _has_material_table(text)
        claims = page.get("identity_claims", {})
        title_station = claims.get("heading_stations", [])
        drawing_station = claims.get("drawing_stations", [])
        status = page.get("identity_status")
        section_route = (page.get("section_context") or {}).get("route")
        if status == "conflicting_title_and_drawing_id" and has_table and route == section_route:
            page["candidate_record_ids"] = []
            page["class"] = "quarantined_identity_conflict"
            page["classification_reason"] = "table page has contradictory title/drawing-id stations in the active route"
            continue
        if status in {"ambiguous_route", "packet_route_conflict"}:
            page["candidate_routes"] = sorted(set(page.get("candidate_routes", [])))
            page["candidate_record_ids"] = []
            page["class"] = "ambiguous_route_detail" if status == "ambiguous_route" else "quarantined_route_conflict"
            page["classification_reason"] = status
            continue
        if status == "packet_station_alias_conflict":
            supported = any(claim["station"] == station and claim["route"] == route and claim["drainage_class"] == drainage_class for claim in schedule_rows)
            if not supported:
                page["candidate_record_ids"] = []
                page["class"] = "unassigned_station_alias"
                page["classification_reason"] = "packet cover and detail/title-block chainages conflict without a matching schedule row"
                continue
        if not (_round_marker(text) or has_table or any(_norm(token["text"]).startswith(("DK=", "D K=")) for token in page["tokens"])):
            continue
        fields = _collect_fields(page, station, route, drainage_class)
        page_fields[page["page"]] = fields
        key = (page.get("packet_id") or "unpacketized", station, route or "unknown", drainage_class or "round")
        page["candidate_group_key"] = list(key)
        page["identity_aliases"] = sorted(set(title_station) | set(drawing_station))
        proposals.setdefault(key, []).append(page)

    for key, instance_pages in list(proposals.items()):
        for page in list(instance_pages):
            claims = page.get("identity_claims", {})
            if len(claims.get("station_candidates", [])) < 2 or _has_material_table(" ".join(token["text"] for token in page["tokens"])):
                continue
            drawing_stations = claims.get("drawing_stations", [])
            if len(drawing_stations) != 1:
                continue
            target_key = (key[0], drawing_stations[0], key[2], key[3])
            if target_key == key or target_key not in proposals:
                continue
            instance_pages.remove(page)
            page["alias_station"] = page["station"]
            page["station"] = drawing_stations[0]
            page["identity_status"] = "station_alias_conflict"
            page["classification_reason"] = "drawing identifier links a detail view to the table-backed asset; title chainage retained as an alias"
            proposals[target_key].append(page)
        if not instance_pages:
            del proposals[key]

    instances = []
    material_rows = []
    evidence_fields = []
    for key, instance_pages in proposals.items():
        packet_id, station, route, drainage_class = key
        route = None if route == "unknown" else route
        record_id = f"c{len(instances) + 1:04d}-{_digest(key)[:8]}"
        fields_by_page = [page_fields.get(page["page"]) or _collect_fields(page, station, route, drainage_class) for page in instance_pages]
        names = list(fields_by_page[0])
        fields = {}
        for name in names:
            all_candidates = [candidate for result in fields_by_page for candidate in result[name]["candidates"]]
            values = {item["value"] for item in all_candidates}
            fields[name] = {
                "value": next(iter(values)) if len(values) == 1 else None,
                "reason": None if len(values) == 1 else "conflicting_source_values" if values else "no_explicit_source_value",
                "candidates": all_candidates,
            }
            for candidate in all_candidates:
                evidence_fields.append({"record_id": record_id, **candidate})
        title = next((
            token["text"]
            for page in instance_pages for token in page["tokens"]
            if station.casefold() in token["text"].casefold()
            and (_round_marker(token["text"]) or re.search(r"D\s*\d", _norm(token["text"])))
        ), None)
        aliases = sorted({alias for page in instance_pages for alias in page.get("identity_aliases", []) if alias != station})
        aliases.extend(sorted({page["alias_station"] for page in instance_pages if page.get("alias_station") and page["alias_station"] != station and page["alias_station"] not in aliases}))
        instance = {
            "record_id": record_id,
            "packet_id": packet_id,
            "station": station,
            "station_aliases": aliases,
            "route": route,
            "drainage_class": drainage_class,
            "drawing_context": title,
            "route_identity_status": "explicit" if route else "ambiguous_or_unresolved",
            "identity_status": "station_alias_conflict" if aliases else "resolved_from_source_titles",
            "page_numbers": sorted(page["page"] for page in instance_pages),
            "fields": fields,
        }
        instances.append(instance)
        for page in instance_pages:
            page["group_id"] = record_id
            page["linked_instances"] = [record_id]
            page_text = " ".join(token["text"] for token in page["tokens"])
            if not _has_material_table(page_text):
                continue
            for row in _material_rows(page):
                row["record_id"] = record_id
                material_rows.append(row)
                for candidate in _table_field_candidates(row):
                    field_name = candidate["field"]
                    all_candidates = [*fields[field_name]["candidates"], candidate]
                    values = {item["value"] for item in all_candidates}
                    fields[field_name].update(
                        candidates=all_candidates,
                        value=next(iter(values)) if len(values) == 1 else None,
                        reason=None if len(values) == 1 else "conflicting_source_values" if values else "no_explicit_source_value",
                    )
                    evidence_fields.append({"record_id": record_id, **candidate})
        openings = _decimal_text(Decimal(fields["openings"]["value"])) if fields["openings"]["value"] is not None else None
        segments = _decimal_text(Decimal(fields["design_segment_count"]["value"])) if fields["design_segment_count"]["value"] is not None else None
        pipe_count = _decimal_text(Decimal(fields["pipe_count"]["value"])) if fields["pipe_count"]["value"] is not None else None
        if openings and segments and pipe_count and Decimal(segments) * Decimal(openings) == Decimal(pipe_count):
            for candidate in fields["design_segment_count"]["candidates"]:
                candidate["count_scope"] = "per_opening"
                candidate["scope_basis"] = "printed pipe-count total reconciles to segments per opening × explicit openings"
            for item in evidence_fields:
                if item.get("record_id") == record_id and item.get("field") == "design_segment_count":
                    item["count_scope"] = "per_opening"
                    item["scope_basis"] = "printed pipe-count total reconciles to segments per opening × explicit openings"

    for claim in schedule_rows:
        station_matches = [item for item in instances if item["station"] == claim["station"] and item["route"] == claim["route"] and item["drainage_class"] == claim["drainage_class"]]
        if not station_matches:
            station_route = [item for item in instances if item["station"] == claim["station"] and item["route"] == claim["route"]]
            if len(station_route) == 1:
                station_route[0]["drainage_class"] = claim["drainage_class"]
                station_matches = station_route
        if claim.get("diameter_m") is not None:
            diameter_matches = [item for item in station_matches if item["fields"]["inner_diameter_m"]["value"] in (None, claim["diameter_m"])]
            if diameter_matches:
                station_matches = diameter_matches
        if len(station_matches) == 1:
            instance = station_matches[0]
            claim["matched_record_id"] = instance["record_id"]
            claim["candidate_record_ids"] = [instance["record_id"]]
            claim["status"] = "matched"
        elif not station_matches:
            claim["candidate_record_ids"] = []
            claim["status"] = "schedule_only"
            continue
        else:
            claim["candidate_record_ids"] = [item["record_id"] for item in station_matches]
            claim["status"] = "ambiguous_schedule_match"
            continue
        for field_name, candidate in (("inner_diameter_m", claim["diameter_evidence"]), ("openings", claim["opening_evidence"])):
            if candidate["value"] is None:
                continue
            instance_field = instance["fields"][field_name]
            all_candidates = [*instance_field["candidates"], candidate]
            values = {item["value"] for item in all_candidates}
            instance_field["candidates"] = all_candidates
            if len(values) == 1:
                instance_field.update(value=next(iter(values)), reason=None)
            else:
                instance_field.update(value=None, reason="conflicting_detail_and_schedule_evidence")
                claim["status"] = "matched_with_conflict"
            evidence_fields.append({"record_id": instance["record_id"], **candidate})
        if claim["page"] not in instance["page_numbers"]:
            instance["page_numbers"].append(claim["page"])
        page_record = pages[claim["page"] - 1]
        page_record.setdefault("linked_instances", []).append(instance["record_id"])
        page_record["group_id"] = f"schedule-p{claim['page']:04d}"
    for instance in instances:
        instance["page_numbers"] = sorted(set(instance["page_numbers"]))
        instance["schedule_rows"] = [row["page"] for row in schedule_rows if row.get("matched_record_id") == instance["record_id"]]
        for page in pages:
            if page.get("group_id") == instance["record_id"] and page.get("identity_status"):
                instance.setdefault("identity_issues", []).append({"page": page["page"], "status": page["identity_status"], "candidate_groups": page.get("candidate_groups", [])})

    for page in pages:
        for token in page["tokens"]:
            token["source_sha256"] = source_hash
            token["page"] = page["page"]

    unassigned_pages = [
        {
            "page": page["page"],
            "station": page.get("station"),
            "class": page["class"],
            "reason": page.get("identity_status", page.get("classification_reason")),
            "candidate_groups": page.get("candidate_groups", []),
        }
        for page in pages
        if page.get("identity_status") in {"ambiguous_route_or_class", "ambiguous_drainage_class"}
    ]
    return {
        "source": str(source.resolve()),
        "source_sha256": source_hash,
        "page_count": len(pages),
        "cache_hits": cache_hits,
        "cache_config_sha256": config_hash,
        "runtime": runtime,
        "config": config,
        "pages": pages,
        "instances": instances,
        "schedule_rows": schedule_rows,
        "unassigned_pages": unassigned_pages,
        "material_rows": material_rows,
        "evidence_fields": evidence_fields,
        "failures": failures,
    }
