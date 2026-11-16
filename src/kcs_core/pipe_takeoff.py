"""Whole-document round-culvert PDF takeoff and auditable DRAFT publication."""

import json
import os
import shutil
from decimal import Decimal, InvalidOperation
from io import BytesIO

import openpyxl
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter

from kcs_core import pipe_document, pipe_scan, workspace as workspace_paths
from kcs_core.pipe_ordering import _format_sheet, _write_cell
from kcs_core.run import sha256_file


class PipeTakeoffError(ValueError):
    """Invalid source/runtime or unsafe publication state."""

    def __init__(self, message):
        super().__init__(message)
        self.errors = [message]


def _reject_reparse(root, path, *, include_target=True):
    stop = path if include_target else path.parent
    try:
        relative = stop.relative_to(root)
    except ValueError as exc:
        raise PipeTakeoffError(f"path escapes selected workspace: {path}") from exc
    current = root
    for part in relative.parts:
        current = current / part
        if os.path.lexists(current) and workspace_paths._reparse(current):
            raise PipeTakeoffError(f"path contains a link or junction: {current}")


def _paths(workspace, pdf, xlsx, evidence, cache):
    root = workspace_paths.resolve_workspace(workspace, cwd=workspace_paths.repository_root())
    source = workspace_paths.workspace_target(root, pdf)
    output = workspace_paths.workspace_target(root, xlsx)
    evidence_dir = workspace_paths.workspace_target(root, evidence)
    cache_dir = workspace_paths.workspace_target(root, cache)
    repo = workspace_paths.repository_root().resolve(strict=True)
    rel = root.relative_to(repo)
    if len(rel.parts) < 2 or rel.parts[0].casefold() != "workspaces" or rel.parts[1].casefold() == "_legacy":
        raise PipeTakeoffError("workspace must be an active directory under workspaces/<job>/")
    out_dir, scratch_dir = root / "out", root / "scratch"
    for path in (out_dir, scratch_dir):
        _reject_reparse(root, path)
        if not path.is_dir():
            raise PipeTakeoffError(f"required workspace directory does not exist: {path}")
    for path in (source, output, evidence_dir, cache_dir):
        _reject_reparse(root, path, include_target=path not in (output, evidence_dir))
    if not source.is_file() or source.suffix.casefold() != ".pdf":
        raise PipeTakeoffError("source must be an existing PDF inside the selected workspace")
    if output.suffix.casefold() != ".xlsx" or output.parent.resolve(strict=True) != out_dir.resolve(strict=True):
        raise PipeTakeoffError("xlsx output must be a new .xlsx directly under the selected workspace out/")
    for path, label in ((evidence_dir, "evidence"), (cache_dir, "cache")):
        try:
            relative = path.relative_to(scratch_dir)
        except ValueError as exc:
            raise PipeTakeoffError(f"{label} must remain under the selected workspace scratch/") from exc
        if not relative.parts:
            raise PipeTakeoffError(f"{label} cannot be the scratch directory itself")
    if not evidence_dir.parent.is_dir() or not cache_dir.parent.is_dir():
        raise PipeTakeoffError("evidence and cache parent directories must already exist")
    if output.exists() or os.path.lexists(output):
        raise PipeTakeoffError(f"xlsx target already exists: {output}")
    if evidence_dir.exists() or os.path.lexists(evidence_dir):
        raise PipeTakeoffError(f"evidence target already exists: {evidence_dir}")
    if cache_dir.exists() and not cache_dir.is_dir():
        raise PipeTakeoffError(f"cache target is not a directory: {cache_dir}")
    return root, source.resolve(strict=True), output, evidence_dir, cache_dir


def _text(value):
    return "" if value is None else str(value)


def _excel_value(cell, value):
    _write_cell(cell, value)
    if isinstance(value, str):
        cell.data_type = "s"


def _decimal(value):
    try:
        result = Decimal(str(value))
        return result if result.is_finite() else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def _instance_row(instance):
    fields = instance["fields"]
    values = {key: fields.get(key, {}).get("value") for key in fields}
    length = _decimal(values.get("culvert_length_m"))
    openings = _decimal(values.get("openings"))
    length_basis = "source explicit culvert length"
    if length is None:
        segment_count = _decimal(values.get("design_segment_count"))
        segment_length = _decimal(values.get("segment_length_m"))
        count_scopes = {
            item.get("count_scope", "unspecified")
            for item in fields.get("design_segment_count", {}).get("candidates", [])
        }
        count_is_per_opening = openings == 1 or count_scopes == {"per_opening"}
        if segment_count is not None and segment_length is not None and count_is_per_opening:
            length = segment_count * segment_length
            values["culvert_length_m"] = format(length, "f")
            length_basis = "explicit labelled segment count × explicit segment length"
            instance.setdefault("derived_fields", {})["culvert_length_m"] = {
                "value": format(length, "f"),
                "status": "derived_preview_operand",
                "rule": length_basis,
                "operands": {
                    "design_segment_count": values["design_segment_count"],
                    "segment_length_m": values["segment_length_m"],
                },
                "pages": instance["page_numbers"],
            }
    preview = None
    inner = _decimal(values.get("inner_diameter_m"))
    wall = _decimal(values.get("wall_thickness_m"))
    openings = _decimal(values.get("openings"))
    if all(value is not None and value > 0 for value in (inner, wall, length, openings)):
        volume = pipe_scan.annulus_volume(inner, wall, length, openings)
        preview = {
            "annulus_m3": str(volume),
            "basis": "source-derived segment count × segment length" if length_basis.startswith("explicit labelled") else "source explicit culvert length",
            "formula": "PIPE_PI/4*((inner+2*wall)^2-inner^2)*length*openings",
            "status": "unapproved_preview",
        }
    instance["preview"] = preview
    return values, preview


def _sheet(book, name, headers, rows):
    ws = book.create_sheet(name)
    ws.append(headers)
    for row in rows:
        ws.append([None] * len(headers))
        row_number = ws.max_row
        for column, value in enumerate(row, 1):
            _excel_value(ws.cell(row_number, column), value)
    _format_sheet(ws)
    ws.oddHeader.center.text = "DRAFT / CHƯA XÁC NHẬN"
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for column in range(1, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(column)].width = min(46, max(14, max(len(_text(ws.cell(row, column).value)) for row in range(1, ws.max_row + 1)) + 2))
    return ws


def _workbook(extraction, run_data, evidence_data, pending):
    book = openpyxl.Workbook()
    overview = book.active
    overview.title = "Tong_Quan"
    overview.append(["DRAFT — CHƯA XÁC NHẬN / KHÔNG PHẢI KHỐI LƯỢNG PHÊ DUYỆT"])
    overview.append(["Source", extraction["source"]])
    overview.append(["Source SHA-256", extraction["source_sha256"]])
    overview.append(["Extraction status", run_data["extraction_status"]])
    overview.append(["Pages", extraction["page_count"]])
    overview.append(["Inventoried pages", run_data["coverage"]["inventoried_pages"]])
    overview.append(["Recognized round-culvert instances", len(extraction["instances"])])
    overview.append(["Material rows", len(extraction["material_rows"])])
    overview.append(["OCR failures", len(extraction["failures"])])
    overview.append(["Preview totals are unapproved and not procurement quantities", "YES"])
    _format_sheet(overview)
    for row in overview.iter_rows():
        for cell in row:
            _excel_value(cell, cell.value)

    page_rows = []
    for page in extraction["pages"]:
        page_rows.append([
            page["page"], page["class"], page.get("group_id"), page.get("station"),
            page.get("route"), page.get("drainage_class"), page["ocr_status"],
            ",".join(page.get("linked_instances", [])),
            page.get("identity_status", page.get("classification_reason")),
        ])
    _sheet(book, "Danh_Muc_Trang", ["Page", "Class", "Group", "Station", "Route", "Drainage class", "OCR", "Linked instances", "Reason"], page_rows)

    detail_rows, component_rows, preview_rows = [], [], []
    for instance in extraction["instances"]:
        values, preview = _instance_row(instance)
        detail_rows.append([
            instance["record_id"], instance["station"], instance["route"], instance["drainage_class"],
            ",".join(map(str, instance["page_numbers"])), values.get("inner_diameter_m"),
            values.get("wall_thickness_m"), values.get("culvert_length_m"),
            values.get("segment_length_m"), values.get("design_segment_count"),
            values.get("openings"), values.get("k1_count"), values.get("k2_count"),
            "pending_review", json.dumps(preview, ensure_ascii=False) if preview else None,
        ])
        for key in ("segment_length_m", "design_segment_count", "k1_count", "k2_count"):
            if values.get(key) is not None:
                component_rows.append([instance["record_id"], key, values[key], "source explicit", ",".join(map(str, instance["page_numbers"]))])
        if preview:
            preview_rows.append(["annulus concrete", "m3", preview["annulus_m3"], "unapproved_preview", instance["record_id"], preview["basis"], preview["formula"]])
    _sheet(book, "Chi_Tiet_Cong", ["Instance", "Station", "Route", "Drainage class", "Pages", "Inner diameter (m)", "Wall (m)", "Culvert length (m)", "Segment length (m)", "Design segments", "Openings", "K1", "K2", "Status", "Preview only"], detail_rows)
    _sheet(book, "Cau_Kien", ["Instance", "Component/field", "Value", "Basis", "Pages"], component_rows)
    material_rows = [[
        row.get("record_id"), row.get("page"), row.get("component"), row.get("unit"),
        row.get("formula_raw"), row.get("reported_quantity"), row.get("status"),
        row.get("row_bbox_view"), ",".join(row.get("token_ids", [])),
    ] for row in extraction["material_rows"]]
    _sheet(book, "Vat_Lieu_Thiet_Ke", ["Instance", "Page", "Component", "Unit", "Printed formula (literal)", "Reported quantity", "Status", "Row bbox", "Token IDs"], material_rows)
    evidence_rows = []
    for item in extraction["evidence_fields"]:
        evidence_rows.append([item.get("record_id"), item["page"], item["field"], item["value"], item["raw"], item["unit"], item["normalization_rule"], item["bbox_view"], item["bbox_source_unrotated_mediabox"], item.get("token_id") or ",".join(item.get("token_ids", []))])
    for item in run_data["schedule_rows"]:
        evidence_rows.append([item.get("matched_record_id"), item["page"], "schedule_row", item["dimension_raw"], item["raw_row"], item["dimension_unit"], item["status"], item["bbox_view"], None, ",".join(item["token_ids"])])
    _sheet(book, "Bang_Chung", ["Instance", "Page", "Field", "Normalized value", "Raw OCR", "Unit", "Rule", "View bbox", "Unrotated bbox", "Token"], evidence_rows)
    pending_rows = [[item.get("record_id"), item.get("page"), item.get("field"), item.get("reason"), json.dumps(item.get("candidates", []), ensure_ascii=False)] for item in pending]
    pending_rows.extend([[None, failure["page"], "page_ocr", failure["reason"], None] for failure in extraction["failures"]])
    _sheet(book, "Chua_Xac_Nhan", ["Instance", "Page", "Field", "Reason", "Alternatives"], pending_rows)
    _sheet(book, "Tong_Hop_Du_Kien", ["Preview item", "Unit", "Preview total", "Status", "Included instance", "Basis", "Formula"], preview_rows)
    for sheet in book.worksheets:
        sheet.sheet_view.showGridLines = True
    return book


def build_document_draft(*, workspace, pdf, xlsx, evidence, cache):
    root, source, output, evidence_dir, cache_dir = _paths(workspace, pdf, xlsx, evidence, cache)
    source_hash = sha256_file(source)
    owned_evidence = False
    owned_output = False
    try:
        extraction = pipe_document.extract_document(source, cache_dir, evidence_dir)
        if extraction["source_sha256"] != source_hash or sha256_file(source) != source_hash:
            raise PipeTakeoffError("source PDF changed during extraction; refusing publication")
        unknown_pages = [page["page"] for page in extraction["pages"] if page["class"] in {"unknown", "failed"}]
        incomplete = bool(extraction["failures"] or unknown_pages)
        pending = []
        for instance in extraction["instances"]:
            for field_name, info in instance["fields"].items():
                if info["value"] is None:
                    pending.append({"record_id": instance["record_id"], "page": instance["page_numbers"], "field": field_name, "reason": info["reason"], "candidates": info["candidates"]})
        schedule_unresolved = [
            row for row in extraction["schedule_rows"] if row["status"] != "matched"
        ]
        incomplete = bool(
            incomplete or pending or schedule_unresolved or extraction["unassigned_pages"]
            or not extraction["instances"]
            or len(extraction["pages"]) != extraction["page_count"]
        )
        coverage = {
            "total_pages": extraction["page_count"],
            "inventoried_pages": len(extraction["pages"]),
            "classified_pages": sum(page["class"] != "unknown" and page["ocr_status"] == "complete" for page in extraction["pages"]),
            "unknown_pages": len(unknown_pages),
            "failed_pages": len(extraction["failures"]),
            "round_culvert_instances": len(extraction["instances"]),
            "schedule_rows": len(extraction["schedule_rows"]),
            "schedule_matched": sum(row["status"] == "matched" for row in extraction["schedule_rows"]),
            "schedule_only": sum(row["status"] == "schedule_only" for row in extraction["schedule_rows"]),
            "schedule_unresolved": len(schedule_unresolved),
            "unassigned_pages": len(extraction["unassigned_pages"]),
            "material_rows": len(extraction["material_rows"]),
            "field_population": {},
        }
        field_names = list(extraction["instances"][0]["fields"]) if extraction["instances"] else []
        for field_name in field_names:
            applicable = len(extraction["instances"])
            populated = sum(item["fields"][field_name]["value"] is not None for item in extraction["instances"])
            coverage["field_population"][field_name] = {"populated": populated, "applicable": applicable, "pending": applicable - populated}
        run_data = {
            "schema_version": 1,
            "source": str(source),
            "source_sha256": source_hash,
            "extraction_status": "incomplete" if incomplete else "complete",
            "approval_status": "DRAFT_UNAPPROVED",
            "included": [],
            "approved_totals": None,
            "confirmed": False,
            "pending": pending,
            "coverage": coverage,
            "instances": extraction["instances"],
            "schedule_rows": extraction["schedule_rows"],
            "unassigned_pages": extraction["unassigned_pages"],
            "material_rows": extraction["material_rows"],
            "failures": extraction["failures"],
            "unresolved_pages": unknown_pages,
            "runtime": extraction["runtime"],
            "config": extraction["config"],
            "cache_config_sha256": extraction["cache_config_sha256"],
            "cache_hits": extraction["cache_hits"],
            "evidence_file": "evidence.json",
            "workbook": str(output),
        }
        evidence_data = {
            "source_sha256": source_hash,
            "cache_config_sha256": extraction["cache_config_sha256"],
            "runtime": extraction["runtime"],
            "pages": extraction["pages"],
            "fields": extraction["evidence_fields"],
        }
        book = _workbook(extraction, run_data, evidence_data, pending)
        workbook_buffer = BytesIO()
        book.save(workbook_buffer)
        workbook_bytes = workbook_buffer.getvalue()
        run_bytes = json.dumps(run_data, ensure_ascii=False, indent=2).encode("utf-8")
        evidence_bytes = json.dumps(evidence_data, ensure_ascii=False, indent=2).encode("utf-8")
        evidence_dir.mkdir(exist_ok=False)
        owned_evidence = True
        for name, content in (("run.json", run_bytes), ("evidence.json", evidence_bytes)):
            with (evidence_dir / name).open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
        with output.open("xb") as stream:
            owned_output = True
            stream.write(workbook_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        return {
            "xlsx": str(output),
            "evidence": str(evidence_dir),
            "run_manifest": str(evidence_dir / "run.json"),
            "source_sha256": source_hash,
            "extraction_status": run_data["extraction_status"],
            "coverage": coverage,
            "population": coverage["field_population"],
            "pending_count": len(pending) + len(extraction["failures"]),
            "cache_hits": extraction["cache_hits"],
        }
    except Exception:
        if owned_output and output.exists():
            output.unlink()
        if owned_evidence and evidence_dir.exists():
            shutil.rmtree(evidence_dir)
        raise
