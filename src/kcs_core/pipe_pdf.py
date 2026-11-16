"""Bounded local OCR extraction from selected culvert PDF regions."""

import argparse
import hashlib
import json
import os
import platform
import re
import unicodedata
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from io import BytesIO
from pathlib import Path

import openpyxl
import pymupdf
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill

from kcs_core import ocrimg, workspace as workspace_paths
from kcs_core.pipe_ordering import _format_sheet, _write_cell
from kcs_core.run import sha256_file

_MAX_PAGES = 4
_MAX_RECORDS = 2
_MAX_REGIONS = 32
_MAX_DPI = 600
_MAX_PIXELS = 20_000_000
_MAX_LAYOUT_BYTES = 256_000
_LAYOUT_KEYS = {
    "schema_version", "source_sha256", "coordinate_space", "view_page_rect",
    "dpi", "language", "light", "regions",
}
_REGION_KEYS = {"id", "record_id", "page", "kind", "bbox"}
_REGION_KINDS = {"title", "station", "openings_diameter", "culvert_type"}
_DETAIL_HEADERS = (
    "record_id", "Lý trình", "Loại cống", "Vật liệu", "Số cửa", "D trong (m)",
    "Chiều dày thành (m)", "Chiều dài (m)", "Đốt thiết kế", "K1 thiết kế",
    "K2 thiết kế", "Quantity status", "Included", "Confirmed", "Approved totals",
    "Evidence IDs",
)


class PipePdfError(ValueError):
    """Named input, extraction or publication failure."""

    def __init__(self, message):
        super().__init__(message)
        self.errors = [message]


def _fail(message):
    raise PipePdfError(message)


def _absolute_checkout_path(value, repo):
    path = Path(value)
    return path if path.is_absolute() else repo / path


def _inside(root, value):
    try:
        return workspace_paths.workspace_target(root, value)
    except (OSError, ValueError) as exc:
        raise PipePdfError(str(exc)) from exc


def _reject_reparse(root, path, *, include_target=True):
    stop = path if include_target else path.parent
    try:
        relative = stop.relative_to(root)
    except ValueError as exc:
        raise PipePdfError(f"path escapes workspace: {path}") from exc
    current = root
    for part in relative.parts:
        current = current / part
        if os.path.lexists(current) and workspace_paths._reparse(current):
            raise PipePdfError(f"path contains a link or junction: {current}")


def _prepare_paths(workspace, pdf, layout, xlsx, evidence):
    repo = workspace_paths.repository_root().resolve(strict=True)
    selected = _absolute_checkout_path(workspace, repo)
    try:
        root = workspace_paths.resolve_workspace(selected, cwd=repo)
        relative = root.relative_to(repo)
    except (OSError, ValueError) as exc:
        raise PipePdfError(str(exc)) from exc
    if len(relative.parts) < 2 or relative.parts[0].casefold() != "workspaces" or relative.parts[1].casefold() == "_legacy":
        _fail("workspace must be an active nested directory under workspaces/<job>/")

    source = _inside(root, pdf)
    manifest = _inside(root, layout)
    output = _inside(root, xlsx)
    evidence_dir = _inside(root, evidence)
    out_dir, scratch_dir = root / "out", root / "scratch"
    for directory, label in ((out_dir, "workspace out directory"), (scratch_dir, "workspace scratch directory")):
        _reject_reparse(root, directory)
        if not directory.is_dir():
            _fail(f"{label} does not exist: {directory}")
    _reject_reparse(root, source)
    _reject_reparse(root, manifest)
    _reject_reparse(root, output, include_target=False)
    _reject_reparse(root, evidence_dir, include_target=False)
    if not source.is_file() or source.suffix.casefold() != ".pdf":
        _fail("pdf must be an existing .pdf file inside the selected workspace")
    if not manifest.is_file() or manifest.suffix.casefold() != ".json":
        _fail("layout must be an existing .json file inside the selected workspace")
    if output.suffix.casefold() != ".xlsx" or output.parent.resolve(strict=True) != out_dir.resolve(strict=True):
        _fail("xlsx must be a new .xlsx directly inside the selected workspace out directory")
    try:
        evidence_relative = evidence_dir.relative_to(scratch_dir)
    except ValueError as exc:
        raise PipePdfError("evidence directory must be inside the selected workspace scratch directory") from exc
    if not evidence_relative.parts or evidence_dir == scratch_dir or not evidence_dir.parent.is_dir():
        _fail("evidence must be a new child of an existing directory under workspace scratch")
    report_path = evidence_dir / "report.json"
    if output == source or output == manifest or os.path.lexists(output):
        _fail(f"xlsx target already exists or aliases an input: {output}")
    if os.path.lexists(evidence_dir) or os.path.lexists(report_path):
        _fail(f"evidence target already exists: {evidence_dir}")
    return root, source.resolve(strict=True), manifest.resolve(strict=True), output, evidence_dir, report_path


def _parse_pages(value):
    if isinstance(value, str):
        items = value.split(",")
        if not items or any(not item.strip().isdigit() for item in items):
            _fail("pages must be a comma-separated list of one-based integers")
        pages = [int(item.strip()) for item in items]
    else:
        try:
            pages = list(value)
        except TypeError as exc:
            raise PipePdfError("pages must be an explicit sequence of one-based integers") from exc
        if any(type(page) is not int for page in pages):
            _fail("pages must contain only one-based integers")
    if not pages or len(pages) > _MAX_PAGES:
        _fail(f"select between one and {_MAX_PAGES} PDF pages")
    if any(page < 1 for page in pages) or len(set(pages)) != len(pages):
        _fail("pages must be unique positive one-based page integers")
    return pages


def _decimal(value):
    text = str(value).strip()
    if not re.fullmatch(r"\d+(?:[.,]\d+)?", text):
        return None, "invalid_decimal"
    if "," in text:
        left, right = text.split(",")
        if len(right) == 3:
            return None, "ambiguous_decimal"
        text = left + "." + right
    try:
        number = Decimal(text)
    except (InvalidOperation, ValueError):
        return None, "invalid_decimal"
    if not number.is_finite() or number <= 0:
        return None, "invalid_decimal"
    return number, None


def _decimal_text(value):
    text = format(value.normalize(), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _bbox(values, label):
    if not isinstance(values, (list, tuple)) or len(values) != 4:
        _fail(f"{label} must contain four finite coordinates")
    try:
        box = tuple(Decimal(str(value)) for value in values)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PipePdfError(f"{label} must contain four finite coordinates") from exc
    if any(not value.is_finite() for value in box):
        _fail(f"{label} must contain four finite coordinates")
    x0, y0, x1, y1 = box
    if x0 >= x1 or y0 >= y1:
        _fail(f"{label} must be an ordered bbox")
    return box


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _layout_data(path, source_hash, selected_pages):
    if path.stat().st_size > _MAX_LAYOUT_BYTES:
        _fail(f"layout exceeds {_MAX_LAYOUT_BYTES} bytes")
    try:
        raw_layout = path.read_bytes()
        if len(raw_layout) > _MAX_LAYOUT_BYTES:
            _fail(f"layout exceeds {_MAX_LAYOUT_BYTES} bytes")
        before = hashlib.sha256(raw_layout).hexdigest()
        payload = json.loads(raw_layout.decode("utf-8"), object_pairs_hook=_unique_json_object)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise PipePdfError(f"cannot read layout JSON: {exc}") from exc
    if not isinstance(payload, dict):
        _fail("layout root must be an object")
    extra = set(payload) - _LAYOUT_KEYS
    missing = _LAYOUT_KEYS - set(payload)
    if extra:
        _fail(f"unsupported layout key(s): {', '.join(sorted(extra))}")
    if missing:
        _fail(f"layout is missing required key(s): {', '.join(sorted(missing))}")
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        _fail("layout schema_version must be integer 1")
    if payload["source_sha256"] != source_hash:
        _fail("layout source SHA-256 does not match the selected PDF")
    if payload["coordinate_space"] != "source_page_view_points":
        _fail("layout coordinate_space must be source_page_view_points")
    if type(payload["dpi"]) is not int or not 1 <= payload["dpi"] <= _MAX_DPI:
        _fail(f"layout dpi must be an integer between 1 and {_MAX_DPI}")
    if payload["language"] != "vie+eng" or payload["light"] is not False:
        _fail("layout must use local vie+eng OCR with light=false")
    try:
        view_rect = _bbox(payload["view_page_rect"], "layout view_page_rect")
    except PipePdfError:
        raise
    if view_rect[0] != 0 or view_rect[1] != 0:
        _fail("layout view_page_rect must start at [0, 0]")
    regions = payload["regions"]
    if not isinstance(regions, list) or not 1 <= len(regions) <= _MAX_REGIONS:
        _fail(f"layout regions must contain between one and {_MAX_REGIONS} entries")
    seen, records, pixel_total = set(), set(), 0
    normalized = []
    for region in regions:
        if not isinstance(region, dict):
            _fail("each layout region must be an object")
        extra = set(region) - _REGION_KEYS
        missing = _REGION_KEYS - set(region)
        if extra:
            _fail(f"unsupported region key(s): {', '.join(sorted(extra))}")
        if missing:
            _fail(f"region is missing required key(s): {', '.join(sorted(missing))}")
        identifier, record_id, page, kind = (region[key] for key in ("id", "record_id", "page", "kind"))
        if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", identifier) or ".." in identifier:
            _fail("region id must be a short path-safe identifier")
        if not isinstance(record_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", record_id) or ".." in record_id:
            _fail("record_id must be a short path-safe identifier")
        if identifier in seen:
            _fail(f"duplicate region id: {identifier}")
        if type(page) is not int or page not in selected_pages:
            _fail(f"region {identifier} page must belong to the explicit selected pages")
        if kind not in _REGION_KINDS:
            _fail(f"unsupported region kind: {kind}")
        box = _bbox(region["bbox"], f"region {identifier} bbox")
        if box[0] < view_rect[0] or box[1] < view_rect[1] or box[2] > view_rect[2] or box[3] > view_rect[3]:
            _fail(f"region {identifier} bbox is outside layout view_page_rect")
        width_px = int(((box[2] - box[0]) * payload["dpi"] / Decimal(72)).to_integral_value(rounding=ROUND_CEILING))
        height_px = int(((box[3] - box[1]) * payload["dpi"] / Decimal(72)).to_integral_value(rounding=ROUND_CEILING))
        pixel_total += width_px * height_px
        if pixel_total > _MAX_PIXELS:
            _fail(f"selected OCR crops exceed the {_MAX_PIXELS}-pixel budget")
        seen.add(identifier)
        records.add(record_id)
        normalized.append({**region, "bbox": box})
    if len(records) > _MAX_RECORDS:
        _fail(f"layout may bind at most {_MAX_RECORDS} records")
    return payload, normalized, before, view_rect


def _matrix_values(matrix):
    return [str(Decimal(str(value))) for value in matrix]


def _point_bbox(box, matrix):
    x0, y0, x1, y1 = box
    corners = [
        pymupdf.Point(float(x), float(y)) * matrix
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    ]
    xs, ys = [Decimal(str(point.x)) for point in corners], [Decimal(str(point.y)) for point in corners]
    return [str(min(xs)), str(min(ys)), str(max(xs)), str(max(ys))]


def _page_numbers(rect):
    return [str(Decimal(str(value))) for value in rect]


def _language_hashes(status):
    directory = status.get("tessdata_dir")
    if not directory:
        _fail("local OCR runtime did not resolve a tessdata directory")
    root = Path(directory)
    hashes = {}
    for language in ("vie", "eng"):
        path = root / f"{language}.traineddata"
        if not path.is_file():
            _fail(f"local OCR runtime is missing {language}.traineddata")
        hashes[language] = sha256_file(path)
    return hashes


def _evidence_id(source_hash, page, region_id):
    return f"{source_hash[:8]}-p{page}-{region_id}"


def _collect_evidence(source_doc, regions, settings, runtime, language_hashes, source_hash, layout_hash):
    by_page = {}
    for region in regions:
        by_page.setdefault(region["page"], []).append(region)
    evidence = []
    rotations = {}
    for number, page_regions in by_page.items():
        original = source_doc.load_page(number - 1)
        view = tuple(Decimal(str(value)) for value in original.rect)
        if view != settings["view_page_rect"]:
            _fail(f"page {number} size does not match layout view_page_rect")
        source_rotation = int(original.rotation)
        rotation_matrix = _matrix_values(original.rotation_matrix)
        derotation_matrix = _matrix_values(original.derotation_matrix)
        normalized_doc = pymupdf.open()
        try:
            normalized_doc.insert_pdf(source_doc, from_page=number - 1, to_page=number - 1)
            normalized = normalized_doc.load_page(0)
            normalized.remove_rotation()
            if int(normalized.rotation) != 0 or tuple(Decimal(str(value)) for value in normalized.rect) != view:
                _fail(f"page {number} could not be normalized on an in-memory copy")
            for region in page_regions:
                bbox = region["bbox"]
                words, chain = ocrimg.ocr_region_words(
                    normalized,
                    [float(value) for value in bbox],
                    dpi=settings["dpi"],
                    language=settings["language"],
                    tessdata_dir=runtime["tessdata_dir"],
                    light=settings["light"],
                )
                identifier = region["id"]
                evidence_id = _evidence_id(source_hash, number, identifier)
                raw_tokens = []
                for word in words:
                    token_box = _bbox(word.get("bbox"), f"OCR bbox for {identifier}")
                    raw_tokens.append({
                        "text": str(word.get("text", "")),
                        "bbox_view": [str(value) for value in token_box],
                        "bbox_source_unrotated_mediabox": _point_bbox(token_box, original.derotation_matrix),
                    })
                evidence.append({
                    "evidence_id": evidence_id,
                    "record_id": region["record_id"],
                    "region_id": identifier,
                    "kind": region["kind"],
                    "source_sha256": source_hash,
                    "layout_sha256": layout_hash,
                    "page": number,
                    "coordinate_space": "source_page_view_points",
                    "bbox_view": [str(value) for value in bbox],
                    "bbox_source_unrotated_mediabox": _point_bbox(bbox, original.derotation_matrix),
                    "source_rotation": source_rotation,
                    "source_mediabox": _page_numbers(original.mediabox),
                    "source_view_rect": _page_numbers(original.rect),
                    "coordinate_transform": {
                        "source_rotation_matrix": rotation_matrix,
                        "source_derotation_matrix": derotation_matrix,
                        "normalized_rotation": int(normalized.rotation),
                        "normalized_mediabox": _page_numbers(normalized.mediabox),
                        "normalized_view_rect": _page_numbers(normalized.rect),
                        "view_to_source_unrotated_mediabox": derotation_matrix,
                        "method": "remove_rotation on an inserted in-memory page copy; original page is unchanged",
                    },
                    "raw_tokens": raw_tokens,
                    "raw_text": " ".join(token["text"] for token in raw_tokens),
                    "ocr_chain": chain,
                    "configuration": {
                        "dpi": settings["dpi"],
                        "language": settings["language"],
                        "light": settings["light"],
                        "max_pixels": _MAX_PIXELS,
                    },
                    "runtime": {
                        "engine": runtime["engine"],
                        "python_version": platform.python_version(),
                        "pymupdf_version": runtime["pymupdf_version"],
                        "tessdata_dir": runtime["tessdata_dir"],
                        "language_data_sha256": language_hashes,
                        "ocr_status": {
                            "languages": runtime["languages"],
                            "smoke": runtime.get("smoke"),
                        },
                    },
                })
        finally:
            normalized_doc.close()
        rotations[str(number)] = source_rotation
    return evidence, rotations


def _clean_text(text):
    return " ".join(str(text).split()).strip(" \t\r\n.,;:|_()[]{}")


def _station_candidates(text, evidence_id):
    candidates = []
    pattern = re.compile(r"(?<![A-Za-z0-9])KM\s*(\d+)\s*\+\s*(\d{3}(?:[.,]\d+)?)(?!\d)", re.IGNORECASE)
    for match in pattern.finditer(text):
        original_chainage = match.group(2)
        if "," in original_chainage and len(original_chainage.rsplit(",", 1)[1]) == 3:
            continue
        token = original_chainage.replace(",", ".")
        try:
            chainage = Decimal(token)
        except InvalidOperation:
            continue
        if not chainage.is_finite() or chainage < 0 or chainage >= 1000:
            continue
        try:
            km = int(match.group(1))
        except ValueError:
            continue
        candidates.append({
            "value": f"Km{km}+{_decimal_text(chainage)}",
            "evidence_ids": [evidence_id],
            "source_operand": match.group(0),
        })
    return candidates


def _title_diameters(text, evidence_id):
    candidates = []
    pattern = re.compile(r"(?<![A-Za-z0-9])D\s*(?:=\s*)?(\d+(?:[.,]\d+)?)\s*(mm|m)\b", re.IGNORECASE)
    for match in pattern.finditer(text):
        number, issue = _decimal(match.group(1))
        if issue:
            continue
        unit = match.group(2).casefold()
        value = number / Decimal(1000) if unit == "mm" else number
        candidates.append({
            "value": value,
            "evidence_ids": [evidence_id],
            "source_operand": match.group(0),
            "unit": unit,
            "normalization_rule": "explicit title unit mm converted by 1000 to m" if unit == "mm" else "explicit title unit m",
        })
    return candidates


def _schedule_candidates(text, evidence_id):
    openings, dimensions = [], []
    problems = []
    pattern = re.compile(r"(?<!\d)(\d{1,2})\s*[x×]\s*(\d+(?:[.,]\d+)?)(?:\s*(mm|m)\b)?", re.IGNORECASE)
    for match in pattern.finditer(text):
        count, token, unit = int(match.group(1)), match.group(2), (match.group(3) or "").casefold()
        if count <= 0:
            continue
        openings.append({"value": count, "evidence_ids": [evidence_id], "source_operand": match.group(1)})
        number, issue = _decimal(token)
        if issue:
            problems.append(issue)
            continue
        dimensions.append({
            "value": number,
            "raw_value": token,
            "unit": unit or None,
            "raw_unit": unit or None,
            "evidence_ids": [evidence_id],
            "source_operand": match.group(0),
            "normalization_rule": (
                "explicit schedule unit mm converted by 1000 to m" if unit == "mm"
                else "explicit schedule unit m" if unit == "m"
                else "unit inherited from corroborating explicit title unit"
            ),
        })
    if not pattern.search(text):
        standalone = re.search(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?:\s*(mm|m)\b)?", text, re.IGNORECASE)
        if standalone:
            problems.append("missing_explicit_openings")
    return openings, dimensions, problems


def _material_candidates(text, evidence_id):
    return [
        {"value": match.group(0).upper(), "evidence_ids": [evidence_id], "source_operand": match.group(0)}
        for match in re.finditer(r"(?<![A-Za-z0-9])BTCT(?![A-Za-z0-9])", text, re.IGNORECASE)
    ]


def _type_candidates(text, evidence_id):
    plain = unicodedata.normalize("NFD", text.casefold())
    plain = "".join(char for char in plain if unicodedata.category(char) != "Mn")
    values = []
    for token, value in (("tron", "Tròn"), ("vuong", "Vuông")):
        if re.search(rf"(?<![a-z]){token}(?![a-z])", plain):
            values.append({"value": value, "evidence_ids": [evidence_id], "source_operand": text})
    return values


def _field(value, evidence_ids, normalization, operands=(), *, reason=None, candidates=()):
    serializable_candidates = []
    for candidate in candidates:
        item = dict(candidate)
        if isinstance(item.get("value"), Decimal):
            item["value"] = _decimal_text(item["value"])
        serializable_candidates.append(item)
    return {
        "value": value,
        "status": "extracted_pending_approval" if value is not None else "pending",
        "reason": reason if value is None else "engineering_approval_required",
        "evidence_ids": list(dict.fromkeys(evidence_ids)),
        "source_operands": list(operands),
        "normalization_rule": normalization,
        "rounding": "none",
        "approval": "pending_engineering",
        "candidates": serializable_candidates,
    }


def _unique_values(candidates):
    by_value = {}
    for candidate in candidates:
        value = candidate["value"]
        key = str(value)
        by_value.setdefault(key, candidate)
        by_value[key]["evidence_ids"] = list(dict.fromkeys(by_value[key]["evidence_ids"] + candidate["evidence_ids"]))
        if candidate.get("source_operand") and candidate["source_operand"] not in by_value[key].setdefault("source_operands", []):
            by_value[key]["source_operands"].append(candidate["source_operand"])
    return list(by_value.values())


def _candidate_field(candidates, evidence_ids, rule, missing_reason, conflict_reason):
    unique = _unique_values(candidates)
    if len(unique) == 1:
        item = unique[0]
        return _field(item["value"], item["evidence_ids"], item.get("normalization_rule", rule), item.get("source_operands", [item.get("source_operand", "")]), candidates=unique)
    if len(unique) > 1:
        return _field(None, evidence_ids, rule, reason=conflict_reason, candidates=unique)
    return _field(None, evidence_ids, rule, reason=missing_reason)


def _record_fields(record_id, evidence):
    regions = [row for row in evidence if row["record_id"] == record_id]
    by_kind = {}
    for row in regions:
        by_kind.setdefault(row["kind"], []).append(row)
    title_rows = by_kind.get("title", [])
    station_rows = by_kind.get("station", [])
    schedule_rows = by_kind.get("openings_diameter", [])
    type_rows = by_kind.get("culvert_type", [])
    all_ids = [row["evidence_id"] for row in regions]
    titles = [(row, _clean_text(row["raw_text"])) for row in title_rows]
    stations = []
    title_stations = []
    title_diameters = []
    materials = []
    title_types = []
    for row, text in titles:
        title_stations.extend(_station_candidates(text, row["evidence_id"]))
        title_diameters.extend(_title_diameters(text, row["evidence_id"]))
        materials.extend(_material_candidates(text, row["evidence_id"]))
        title_types.extend(_type_candidates(text, row["evidence_id"]))
    for row in station_rows:
        stations.extend(_station_candidates(_clean_text(row["raw_text"]), row["evidence_id"]))
    schedule_openings, schedule_dimensions, schedule_problems = [], [], []
    for row in schedule_rows:
        openings, dimensions, problems = _schedule_candidates(_clean_text(row["raw_text"]), row["evidence_id"])
        schedule_openings.extend(openings)
        schedule_dimensions.extend(dimensions)
        schedule_problems.extend(problems)

    title_station_values = _unique_values(title_stations)
    schedule_station_values = _unique_values(stations)
    station_ids = [row["evidence_id"] for row in title_rows + station_rows]
    if len(title_station_values) > 1 or len(schedule_station_values) > 1:
        station = _field(None, station_ids, "parse strict KM+chainage; conflicts remain blank", reason="conflicting_station_evidence", candidates=title_station_values + schedule_station_values)
    elif not title_station_values and not schedule_station_values:
        station = _field(None, station_ids, "parse strict KM+chainage; no token means no station", reason="missing_station_evidence")
    elif not title_station_values or not schedule_station_values:
        station = _field(None, station_ids, "title and schedule station must corroborate", reason="station_not_corroborated", candidates=title_station_values + schedule_station_values)
    elif title_station_values[0]["value"] != schedule_station_values[0]["value"]:
        station = _field(None, station_ids, "title and schedule station must match exactly", reason="conflicting_station_evidence", candidates=title_station_values + schedule_station_values)
    else:
        value = title_station_values[0]["value"]
        station = _field(value, station_ids, "strict KM+chainage; title and schedule match", [title_station_values[0].get("source_operand", ""), schedule_station_values[0].get("source_operand", "")], candidates=title_station_values + schedule_station_values)

    binding_reason = None
    if station["value"] is None:
        binding_reason = {
            "conflicting_station_evidence": "schedule_binding_station_conflict",
            "missing_station_evidence": "schedule_binding_station_missing",
        }.get(station["reason"], "schedule_binding_station_not_corroborated")
    schedule_ids = [row["evidence_id"] for row in schedule_rows]
    if binding_reason:
        openings = _field(
            None, schedule_ids, "schedule openings require a corroborated title/schedule station",
            reason=binding_reason, candidates=schedule_openings,
        )
    else:
        openings = _candidate_field(
            schedule_openings, schedule_ids,
            "positive explicit openings count before x in the bound schedule region",
            "missing_explicit_openings", "conflicting_openings_evidence",
        )

    title_values = {_decimal_text(candidate["value"]) for candidate in title_diameters}
    title_units = {candidate["unit"] for candidate in title_diameters}
    dimensions = []
    unresolved_dimensions = []
    dimension_problems = list(schedule_problems)
    for candidate in schedule_dimensions:
        unit = candidate["raw_unit"]
        raw_value = Decimal(candidate["raw_value"])
        if unit == "mm":
            value = raw_value / Decimal(1000)
            rule = "explicit schedule unit mm converted by 1000 to m"
        elif unit == "m":
            value = raw_value
            rule = "explicit schedule unit m"
        elif len(title_values) == 1 and title_units == {"m"}:
            value = raw_value
            rule = "unit inherited from corroborating explicit title unit m"
        else:
            dimension_problems.append("ambiguous_decimal_or_missing_unit")
            unresolved_dimensions.append({
                **candidate,
                "normalization_rule": "schedule unit unresolved; no corroborated metre basis",
                "raw_forms": [{
                    "value": candidate["raw_value"], "unit": unit,
                    "operand": candidate["source_operand"],
                    "evidence_ids": candidate["evidence_ids"],
                }],
            })
            continue
        dimensions.append({
            **candidate,
            "value": value,
            "unit": "m",
            "normalization_rule": rule,
            "raw_forms": [{
                "value": candidate["raw_value"], "unit": unit,
                "operand": candidate["source_operand"],
                "evidence_ids": candidate["evidence_ids"],
            }],
        })

    diameter_ids = [row["evidence_id"] for row in title_rows + schedule_rows]
    diameter = None
    diameter_reason = binding_reason
    dimension_values = {_decimal_text(candidate["value"]) for candidate in dimensions}
    if diameter_reason is None and (len(title_values) > 1 or len(dimension_values) > 1):
        diameter_reason = "conflicting_diameter_evidence"
    elif diameter_reason is None and not title_diameters:
        diameter_reason = "missing_explicit_title_unit"
    elif diameter_reason is None and any(
        problem in {"ambiguous_decimal", "ambiguous_decimal_or_missing_unit"}
        for problem in dimension_problems
    ):
        diameter_reason = "ambiguous_decimal_or_missing_unit"
    elif diameter_reason is None and not dimensions:
        diameter_reason = "missing_explicit_schedule_dimensions"
    elif diameter_reason is None:
        title_value = title_diameters[0]["value"]
        schedule_value = dimensions[0]["value"]
        if title_value != schedule_value:
            diameter_reason = "conflicting_diameter_evidence"
        else:
            diameter = _decimal_text(schedule_value)
    if diameter is not None:
        title_source = title_diameters[0]
        schedule_source = dimensions[0]
        rule = schedule_source["normalization_rule"]
        operands = [title_source["source_operand"], *(item["source_operand"] for item in dimensions)]
        diameter_field = _field(diameter, diameter_ids, rule, operands, candidates=title_diameters + dimensions)
    else:
        diameter_field = _field(
            None, diameter_ids,
            "title and bound schedule diameter must match after conversion to metres",
            reason=diameter_reason or "missing_selected_source",
            candidates=title_diameters + dimensions + unresolved_dimensions,
        )

    materials_field = _candidate_field(
        materials, [row["evidence_id"] for row in title_rows],
        "explicit BTCT title token", "missing_material_token", "conflicting_material_evidence",
    )
    type_candidates = list(title_types)
    for row in type_rows:
        type_candidates.extend(_type_candidates(_clean_text(row["raw_text"]), row["evidence_id"]))
    type_field = _candidate_field(
        type_candidates, [row["evidence_id"] for row in title_rows + type_rows],
        "explicit culvert type token in the matching title or bound type region",
        "missing_culvert_type_token", "conflicting_culvert_type_evidence",
    )

    fields = {
        "station": station,
        "culvert_type": type_field,
        "material": materials_field,
        "openings": openings,
        "inner_diameter_m": diameter_field,
    }
    for name in ("wall_thickness_m", "length_m", "design_segments", "k1_design", "k2_design"):
        fields[name] = _field(None, all_ids, "none; no supported operand in selected OCR regions", reason="missing_selected_source")
    return fields


def _make_workbook(records):
    workbook = openpyxl.Workbook()
    detail = workbook.active
    detail.title = "Chi_Tiet_Cong"
    evidence_sheet = workbook.create_sheet("Bang_Chung")
    pending_sheet = workbook.create_sheet("Chua_Xac_Nhan")
    sheets = (detail, evidence_sheet, pending_sheet)
    headers = (
        _DETAIL_HEADERS,
        ("Evidence ID", "Region ID", "Record ID", "Kind", "Page", "Source SHA-256", "View bbox", "Source bbox", "Coordinate transform", "Raw text", "Raw tokens", "OCR chain", "Configuration", "Runtime"),
        ("Record ID", "Field", "Value", "Reason", "Candidates", "Evidence IDs", "Normalization rule", "Source operands", "Approval"),
    )
    for ws, columns in zip(sheets, headers):
        ws.append(["DRAFT / CHƯA XÁC NHẬN — PDF OCR proposal; engineering approval pending"])
        if len(columns) > 1:
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns))
        ws.append(list(columns))
        ws.oddHeader.center.text = "DRAFT / CHƯA XÁC NHẬN"
        ws.print_title_rows = "1:2"
        _format_sheet(ws)
        ws.freeze_panes = "A3"
        ws.auto_filter.ref = f"A2:{openpyxl.utils.get_column_letter(len(columns))}2"
        for cell in ws[2]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="375A7F")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[2].height = 34

    for record in records:
        fields = record["fields"]
        evidence_ids = list(dict.fromkeys(eid for field in fields.values() for eid in field["evidence_ids"]))
        row = [
            record["record_id"], fields["station"]["value"], fields["culvert_type"]["value"],
            fields["material"]["value"], fields["openings"]["value"],
            Decimal(fields["inner_diameter_m"]["value"]) if fields["inner_diameter_m"]["value"] else None,
            None, None, None, None, None, "pending_missing_operands", None, False, None,
            json.dumps(evidence_ids, ensure_ascii=True),
        ]
        detail_row = detail.max_row + 1
        for column, value in enumerate(row, 1):
            _write_cell(detail.cell(detail_row, column), value)
        for name, column in (("station", 2), ("culvert_type", 3), ("material", 4), ("openings", 5), ("inner_diameter_m", 6)):
            field = fields[name]
            if field["value"] is not None:
                detail.cell(detail_row, column).comment = Comment(
                    "Evidence IDs: " + ", ".join(field["evidence_ids"]), "KCS Tool"
                )
        for index in range(1, detail.max_column + 1):
            detail.cell(detail_row, index).alignment = Alignment(wrap_text=True, vertical="top")

    all_evidence = [item for record in records for item in record["evidence"]]
    for item in all_evidence:
        row = [
            item["evidence_id"], item["region_id"], item["record_id"], item["kind"], item["page"],
            item["source_sha256"], json.dumps(item["bbox_view"], ensure_ascii=True),
            json.dumps(item["bbox_source_unrotated_mediabox"], ensure_ascii=True),
            json.dumps(item["coordinate_transform"], ensure_ascii=True), item["raw_text"],
            json.dumps(item["raw_tokens"], ensure_ascii=True), json.dumps(item["ocr_chain"], ensure_ascii=True),
            json.dumps(item["configuration"], ensure_ascii=True), json.dumps(item["runtime"], ensure_ascii=True),
        ]
        evidence_row = evidence_sheet.max_row + 1
        for column, value in enumerate(row, 1):
            _write_cell(evidence_sheet.cell(evidence_row, column), value)

    for record in records:
        for name, field in record["fields"].items():
            row = [
                record["record_id"], name, field["value"], field["reason"],
                json.dumps(field["candidates"], ensure_ascii=True),
                json.dumps(field["evidence_ids"], ensure_ascii=True),
                field["normalization_rule"], json.dumps(field["source_operands"], ensure_ascii=True),
                field["approval"],
            ]
            pending_row = pending_sheet.max_row + 1
            for column, value in enumerate(row, 1):
                _write_cell(pending_sheet.cell(pending_row, column), value)

    for ws, widths in (
        (detail, {1: 18, 2: 20, 3: 18, 4: 14, 5: 12, 6: 16, 7: 18, 8: 16, 9: 16, 10: 14, 11: 14, 12: 28, 16: 55}),
        (evidence_sheet, {1: 34, 2: 20, 3: 18, 4: 22, 5: 9, 6: 68, 7: 28, 8: 32, 9: 55, 10: 55, 11: 60, 12: 60, 13: 32, 14: 55}),
        (pending_sheet, {1: 18, 2: 22, 3: 18, 4: 36, 5: 60, 6: 55, 7: 56, 8: 24}),
    ):
        _format_sheet(ws, widths)
        ws.freeze_panes = "A3"
        ws.auto_filter.ref = f"A2:{openpyxl.utils.get_column_letter(ws.max_column)}{ws.max_row}"
    stream = BytesIO()
    workbook.save(stream)
    workbook.close()
    return stream.getvalue()


def _json_bytes(payload):
    return json.dumps(payload, ensure_ascii=True, indent=2, allow_nan=False).encode("utf-8") + b"\n"


def _publish(output, evidence_dir, report_path, workbook_bytes, report_builder, source, layout, source_hash, layout_hash):
    created_output = False
    created_evidence = False
    created_report = False
    try:
        if sha256_file(source) != source_hash or sha256_file(layout) != layout_hash:
            _fail("source or layout changed before publication")
        with output.open("xb") as stream:
            created_output = True
            stream.write(workbook_bytes)
        evidence_dir.mkdir()
        created_evidence = True
        source_after, layout_after = sha256_file(source), sha256_file(layout)
        if source_after != source_hash or layout_after != layout_hash:
            _fail("source or layout changed during publication")
        with report_path.open("xb") as stream:
            created_report = True
            stream.write(_json_bytes(report_builder(source_after, layout_after, hashlib.sha256(workbook_bytes).hexdigest())))
        if sha256_file(source) != source_hash or sha256_file(layout) != layout_hash:
            _fail("source or layout changed after publication")
    except Exception as exc:
        if created_report:
            report_path.unlink(missing_ok=True)
        if created_evidence:
            try:
                evidence_dir.rmdir()
            except OSError:
                pass
        if created_output:
            output.unlink(missing_ok=True)
        if isinstance(exc, PipePdfError):
            raise
        if isinstance(exc, FileExistsError):
            raise PipePdfError(f"exclusive publication target already exists: {exc.filename or exc}") from exc
        raise PipePdfError(f"publication failed: {type(exc).__name__}: {exc}") from exc


def build_pdf_draft(*, workspace, pdf, pages, layout, xlsx, evidence):
    """Extract only explicitly configured regions and publish a new DRAFT XLSX."""
    selected_pages = _parse_pages(pages)
    root, source, manifest, output, evidence_dir, report_path = _prepare_paths(
        workspace, pdf, layout, xlsx, evidence
    )
    source_hash = sha256_file(source)
    layout_data, regions, layout_hash, view_rect = _layout_data(manifest, source_hash, selected_pages)
    try:
        runtime = ocrimg.ocr_status()
    except Exception as exc:
        raise PipePdfError(f"local OCR status failed: {type(exc).__name__}: {exc}") from exc
    if runtime.get("missing") or runtime.get("smoke", {}).get("ok") is not True:
        missing = ", ".join(runtime.get("missing") or []) or "local OCR smoke test failed"
        _fail(f"local OCR is unavailable: {missing}")
    if runtime.get("languages") != {"vie": True, "eng": True}:
        _fail("local OCR requires both vie and eng language data")
    language_hashes = _language_hashes(runtime)
    settings = {
        "dpi": layout_data["dpi"], "language": layout_data["language"],
        "light": layout_data["light"], "view_page_rect": view_rect,
    }
    source_doc = None
    try:
        source_doc = pymupdf.open(source)
        if any(page > source_doc.page_count for page in selected_pages):
            _fail(f"selected page exceeds PDF page count {source_doc.page_count}")
        evidence_rows, rotations = _collect_evidence(
            source_doc, regions, settings, runtime, language_hashes, source_hash, layout_hash
        )
    except PipePdfError:
        raise
    except Exception as exc:
        raise PipePdfError(f"selected-page PDF/OCR extraction failed: {type(exc).__name__}: {exc}") from exc
    finally:
        if source_doc is not None:
            source_doc.close()

    source_hash_after_ocr, layout_hash_after_ocr = sha256_file(source), sha256_file(manifest)
    if source_hash_after_ocr != source_hash or layout_hash_after_ocr != layout_hash:
        _fail("source changed during extraction" if source_hash_after_ocr != source_hash else "layout changed during extraction")
    records = []
    for record_id in dict.fromkeys(region["record_id"] for region in regions):
        fields = _record_fields(record_id, evidence_rows)
        missing = [name for name, field in fields.items() if field["value"] is None]
        records.append({
            "record_id": record_id,
            "fields": fields,
            "quantity_status": "pending_missing_operands",
            "missing_operands": missing,
            "included": False,
            "confirmed": False,
            "approved_totals": None,
            "evidence": [item for item in evidence_rows if item["record_id"] == record_id],
        })
    workbook_bytes = _make_workbook(records)
    report_base = {
        "schema_version": 1,
        "status": "paused",
        "scope": {"pages": selected_pages, "record_count": len(records), "whole_document_extracted": False},
        "source": str(source.relative_to(root)),
        "source_sha256": source_hash,
        "source_hash_before": source_hash,
        "source_hash_after": source_hash_after_ocr,
        "layout": str(manifest.relative_to(root)),
        "layout_sha256": layout_hash,
        "layout_hash_before": layout_hash,
        "layout_hash_after": layout_hash_after_ocr,
        "source_rotation_pages": rotations,
        "runtime": {
            "engine": runtime["engine"],
            "pymupdf_version": runtime["pymupdf_version"],
            "python_version": platform.python_version(),
            "languages": runtime["languages"],
            "language_data_sha256": language_hashes,
            "ocr_smoke": runtime["smoke"],
        },
        "configuration": {
            "coordinate_space": layout_data["coordinate_space"],
            "dpi": settings["dpi"], "language": settings["language"], "light": settings["light"],
            "maximum_pages": _MAX_PAGES, "maximum_records": _MAX_RECORDS,
            "maximum_regions": _MAX_REGIONS, "maximum_dpi": _MAX_DPI, "maximum_pixels": _MAX_PIXELS,
        },
        "input_xlsx": None,
        "reference_xlsx_read": False,
        "records": records,
        "evidence": evidence_rows,
        "included": [],
        "approved_totals": None,
        "confirmed": False,
        "engineering_approval": "pending",
        "quantity_status": "pending_missing_operands",
        "blockers": ["engineering geometry/unit/scope confirmation", "missing wall/length/design counts and quantities"],
    }

    def report_builder(source_after, layout_after, workbook_hash):
        return {**report_base, "source_hash_after": source_after, "layout_hash_after": layout_after,
                "xlsx": str(output.relative_to(root)), "xlsx_sha256": workbook_hash,
                "report": str(report_path.relative_to(root))}

    _publish(output, evidence_dir, report_path, workbook_bytes, report_builder, source, manifest, source_hash, layout_hash)
    return {
        "status": "paused",
        "xlsx_path": str(output),
        "report_path": str(report_path),
        "rows": len(records),
        "included": [],
        "approved_totals": None,
        "confirmed": False,
    }


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise PipePdfError(message)


def main(argv=None):
    parser = _ArgumentParser(description="Extract bounded culvert fields from selected PDF regions into a new DRAFT XLSX")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--pdf", required=True, help="checkout-root-relative PDF path")
    parser.add_argument("--pages", required=True, help="comma-separated one-based PDF pages")
    parser.add_argument("--layout", required=True, help="checkout-root-relative trusted region-layout JSON")
    parser.add_argument("--xlsx", required=True, help="new checkout-root-relative XLSX under workspace out/")
    parser.add_argument("--evidence", required=True, help="new checkout-root-relative evidence directory under workspace scratch/")
    try:
        args = parser.parse_args(argv)
        repo = workspace_paths.repository_root().resolve(strict=True)
        result = build_pdf_draft(
            workspace=_absolute_checkout_path(args.workspace, repo),
            pdf=_absolute_checkout_path(args.pdf, repo),
            pages=args.pages,
            layout=_absolute_checkout_path(args.layout, repo),
            xlsx=_absolute_checkout_path(args.xlsx, repo),
            evidence=_absolute_checkout_path(args.evidence, repo),
        )
        print(json.dumps(result, ensure_ascii=True, allow_nan=False))
        return 2
    except PipePdfError as exc:
        print(json.dumps({"status": "error", "error": str(exc), "errors": exc.errors}, ensure_ascii=True))
        return 1
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
