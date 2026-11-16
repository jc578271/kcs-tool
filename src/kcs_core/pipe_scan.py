"""Circular-culvert (cống tròn) scan and title-sheet index.

`scan_raster` exports image-only pages as previews; pixels are never metres.
`index_titles` reads short Unicode title sheets (diameter, chainage, barrels).
It does not measure drawings and it does not emit m3. No row becomes a concrete
quantity until a person sets a scale and the four metre dimensions. OCR,
box-culvert takeoff and the K95/K98 path are untouched.
"""

import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pymupdf

from kcs_core import culvert, pdfimg
from kcs_core.run import sha256_file

# Decimal pi written as a string: never math.pi and never a float (D-05).
PIPE_PI = Decimal("3.14159265358979323846")

# The four metre dimensions a human must supply on every row.
_ROW_DIMENSIONS = ("inner_diameter_m", "wall_thickness_m", "length_m", "count")


class PipeScanError(Exception):
    """Named aggregate error (PdfImgError shape); .errors drives _error_envelope."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _dir(run_dir: Path) -> Path:
    return Path(run_dir) / "culvert" / "pipe_scan"


def _dec(value) -> Decimal | None:
    """Decimal(str(value)) or None — never Decimal(float) (D-05)."""
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def scan_raster(run_dir: Path, source) -> dict:
    """Classify every page of a recorded PDF and export an image_or_scan page
    as a preview PNG under run/culvert/pipe_scan/pages/ (T-pipe-01/T-pipe-02).

    Only pdfimg.require_recorded_source may open the document; the PNG name is
    p{n}.png from the page index, never a PDF name, and the document is never
    saved. Page point size and pixel size are stored; metres stays null and
    pixels_are_metres is false because a pixel is not a metre (D-05)."""
    run_dir = Path(run_dir)
    src = pdfimg.require_recorded_source(run_dir, Path(source))
    sha = sha256_file(src)
    pages_dir = _dir(run_dir) / "pages"
    inventory_path = _dir(run_dir) / "inventory.json"
    pdfimg.require_run_artifact(run_dir, inventory_path)
    doc = pymupdf.open(src)
    pages: list[dict] = []
    try:
        for n, page in enumerate(doc):
            word_count = len(page.get_text("words"))
            image_count = len(page.get_images(full=True))
            drawing_count = len(page.get_drawings())  # count only, never persisted
            verdict = culvert.classify_page(word_count, image_count, drawing_count)
            record = {
                "page": n,
                "class": verdict["class"],
                "word_count": word_count,
                "image_count": image_count,
                "drawing_count": drawing_count,
                "pdf_width_pt": str(Decimal(str(page.rect.width))),
                "pdf_height_pt": str(Decimal(str(page.rect.height))),
                "metres": None,
                "png": None,
                "pixel_width": None,
                "pixel_height": None,
            }
            if verdict["class"] == "image_or_scan":
                png = pages_dir / f"p{n}.png"
                pdfimg.require_run_artifact(run_dir, png)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
                png.parent.mkdir(parents=True, exist_ok=True)
                png.write_bytes(pix.tobytes("png"))
                record["png"] = str(png)
                record["pixel_width"] = int(pix.width)
                record["pixel_height"] = int(pix.height)
            pages.append(record)
    finally:
        doc.close()
    inventory = {
        "source": str(src),
        "sha256": sha,
        "pixels_are_metres": False,
        "pages": pages,
    }
    inventory_path.parent.mkdir(parents=True, exist_ok=True)
    inventory_path.write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return inventory


def save_rows(run_dir: Path, rows) -> dict:
    """Store the human-entered rows verbatim in rows.json (T-pipe-02).

    A row_id is an identity, not a path: a slash, a backslash or the two-dot
    segment is refused with nothing written, and a duplicate is refused the same
    way. Scale is stored as text and never parsed into a factor, and the PNG is
    never read to fill a field."""
    run_dir = Path(run_dir)
    rows_path = _dir(run_dir) / "rows.json"
    pdfimg.require_run_artifact(run_dir, rows_path)
    if not isinstance(rows, list):
        raise PipeScanError(["rows must be a JSON list of row objects (T-pipe-03)"])
    errors: list[str] = []
    seen: set[str] = set()
    stored: list[dict] = []
    for row in rows:
        row_id = row.get("row_id") if isinstance(row, dict) else None
        if (
            not isinstance(row_id, str)
            or row_id in seen
            or not pdfimg._valid_section_name(row_id)
            or ".." in row_id
        ):
            errors.append(
                f"invalid row_id {row_id!r}: a non-empty, unique id without a path "
                "separator or '..' is required (T-pipe-02)"
            )
            continue
        seen.add(row_id)
        stored.append(
            {
                "row_id": row_id,
                "confirmed": row.get("confirmed"),
                "scale": row.get("scale"),
                **{key: row.get(key) for key in _ROW_DIMENSIONS},
            }
        )
    if errors:
        raise PipeScanError(errors)
    payload = {"rows": stored}
    rows_path.parent.mkdir(parents=True, exist_ok=True)
    rows_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def _row_verdict(row) -> tuple[str | None, tuple | None]:
    """First failure wins: not_confirmed, scale_missing, dimension_missing,
    dimension_not_positive (T-pipe-03). The string "true" is not confirmed."""
    if row.get("confirmed") is not True:
        return "not_confirmed", None
    scale = row.get("scale")
    if not (isinstance(scale, str) and scale.strip()):
        return "scale_missing", None
    dims: list[Decimal] = []
    for key in _ROW_DIMENSIONS:
        value = _dec(row.get(key))
        if value is None:
            return "dimension_missing", None
        dims.append(value)
    if any(value <= 0 for value in dims):
        return "dimension_not_positive", None
    return None, tuple(dims)


def annulus_volume(inner: Decimal, thickness: Decimal, length: Decimal, count: Decimal) -> Decimal:
    """Compute a source-evidenced hollow pipe volume using the established Decimal order."""
    outer = inner + 2 * thickness
    # Keep PIPE_PI * delta / 4 first: serialized trailing zeros are a regression contract.
    return PIPE_PI * (outer * outer - inner * inner) / Decimal(4) * length * count


def volume(run_dir: Path) -> dict:
    """One Decimal annulus per CONFIRMED row, summed into total_m3 (T-pipe-03).

    Reads only rows.json and opens no PDF: a raster guess can never become m3.
    Outer diameter is inner plus twice the wall thickness and the volume is
    PIPE_PI/4 * (outer^2 - inner^2) * length * count. An empty included set
    gives total_m3 null, never the character zero."""
    run_dir = Path(run_dir)
    rows_path = _dir(run_dir) / "rows.json"
    if not rows_path.exists():
        raise PipeScanError([f"no saved rows at {rows_path}; save them with --rows first"])
    volume_path = _dir(run_dir) / "volume.json"
    pdfimg.require_run_artifact(run_dir, volume_path)
    rows = json.loads(rows_path.read_text(encoding="utf-8")).get("rows", [])
    included: list[dict] = []
    excluded: list[dict] = []
    total = Decimal(0)
    for row in rows:
        row_id = row.get("row_id")
        reason, dims = _row_verdict(row)
        if reason is not None:
            excluded.append({"row_id": row_id, "reason": reason})
            continue
        inner, thickness, length, count = dims
        row_volume = annulus_volume(inner, thickness, length, count)
        included.append({"row_id": row_id, "volume_m3": str(row_volume)})
        total += row_volume
    payload = {
        "total_m3": str(total) if included else None,
        "included": included,
        "excluded": excluded,
    }
    volume_path.parent.mkdir(parents=True, exist_ok=True)
    volume_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


# Title sheets are at most 7 words. Drawing sheets are thousands (a wrapped
# insert_text still lands above this). ponytail: word cap, not a layout parser.
_TITLE_WORD_CAP = 12
_TITLE = re.compile(
    r"CỐNG TRÒN(?P<super> SIÊU CAO)? BTCT "
    r"(?:(?P<barrels>\d+)?D)(?P<dia>\d+(?:\.\d+)?)M "
    r"KM(?P<km>\d+\+\d+(?:\.\d+)?)"
)


def index_titles(source) -> list[dict]:
    """Read short 'CỐNG TRÒN … D…M KM…' title sheets. Not a quantity takeoff."""
    src = Path(source)
    if not src.is_file():
        raise PipeScanError([f"source not found: {src}"])
    doc = pymupdf.open(src)
    rows: list[dict] = []
    try:
        for n, page in enumerate(doc):
            words = page.get_text("words")
            if len(words) > _TITLE_WORD_CAP:
                continue
            text = " ".join(word[4] for word in words)
            match = _TITLE.search(text)
            if match is None:
                continue
            if match.group("super"):
                route = "siêu cao"
            elif "ĐƯỜNG GOM" in text:
                route = "đường gom"
            else:
                route = "tuyến chính"
            rows.append(
                {
                    "page": n + 1,
                    "barrels": int(match.group("barrels") or "1"),
                    "diameter_m": str(Decimal(match.group("dia"))),
                    "chainage": match.group("km"),
                    "route": route,
                    "title": match.group(0),
                }
            )
    finally:
        doc.close()
    return rows


def write_catalog(source, dest) -> dict:
    """Write a new .xlsx index beside neither the source nor an existing file."""
    src = Path(source).resolve()
    out = Path(dest).resolve()
    if out.suffix.lower() != ".xlsx":
        raise PipeScanError(["catalog output must be a new .xlsx"])
    if out.exists():
        raise PipeScanError(["catalog output already exists"])
    if out == src or src.parent == out.parent or src.parent in out.parents:
        raise PipeScanError(["refusing to write the catalog beside the source PDF"])
    rows = index_titles(src)
    out.parent.mkdir(parents=True, exist_ok=True)
    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    sheet.title = "cong_tron"
    sheet.append(["page", "barrels", "diameter_m", "chainage", "route", "title"])
    for row in rows:
        sheet.append(
            [
                row["page"],
                row["barrels"],
                row["diameter_m"],
                row["chainage"],
                row["route"],
                row["title"],
            ]
        )
    book.save(out)
    return {
        "count": len(rows),
        "xlsx": str(out),
        "note": "title-sheet index only; not concrete m3",
        "rows": rows,
    }
