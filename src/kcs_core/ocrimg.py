"""Local OCR runtime for culvert scans (Phase 10, PDF-07, PDF-08, D-09..D-11).

The engine is the Tesseract build bundled inside the pymupdf wheel; the only
per-machine asset is the tessdata folder with vie/eng traineddata files. This
module NEVER installs anything, never touches the network and never changes
machine-wide env (no setx): a scan op either finds the files (resolve order
below) or raises the named OcrError with the next action kcs ocr --setup.

Clip-OCR pipeline (RESEARCH Pattern 1, probe-verified on this machine
2026-09-13): render ONLY the kept-region clip (pymupdf reads the clip in
unrotated mediabox space), OCR the pixmap in-process via Pixmap.pdfocr_tobytes,
then map the OCR page-points back into the same unrotated_mediabox space the
Phase 09 locators use. Page.get_textpage_ocr is deliberately never called: on
a rotated page its bbox lands in view space and breaks the locator contract.
The source document is never saved.
"""

import os
from decimal import Decimal
from pathlib import Path

import pymupdf

from kcs_core import pdfimg

# D-11: the default per-user tessdata folder (no admin, no machine config).
# ocr-setup (10-04) fills it and records provenance beside it; scan ops only
# read here.
DEFAULT_TESSDATA_DIR = (
    Path(os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local"))
    / "kcs-tool"
    / "tessdata"
)

# The two language files Phase 10 requires; both must exist for a scan op (D-09).
_LANG_FILES = ("vie.traineddata", "eng.traineddata")

DEFAULT_DPI = 300
DEFAULT_LANGUAGE = "vie+eng"

_ENGINE = "pymupdf-bundled-tesseract"
_NEXT_ACTION = "kcs ocr --setup (D-09)"


class OcrError(Exception):
    """Named aggregate error (PdfImgError shape); .errors drives _error_envelope."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _resolve_tessdata(tessdata_dir=None):
    """The tessdata resolve order (never persisted, never setx): an explicit
    directory argument, then the process-local TESSDATA_PREFIX, then the
    per-user kcs-tool folder when it holds BOTH language files, then
    pymupdf.get_tessdata() last (a Tesseract installation the docs say should
    probably not be relied upon). Returns a Path or None — file presence is
    checked by the callers."""
    if tessdata_dir:
        return Path(tessdata_dir)
    prefix = os.environ.get("TESSDATA_PREFIX")
    if prefix:
        return Path(prefix)
    if all((DEFAULT_TESSDATA_DIR / f).is_file() for f in _LANG_FILES):
        return DEFAULT_TESSDATA_DIR
    try:
        found = pymupdf.get_tessdata()
    except Exception:  # RuntimeError when Tesseract is not installed
        return None
    return Path(found) if found else None


def require_ocr(tessdata_dir=None) -> Path:
    """Guard for every scan op (PDF-08): resolve the tessdata dir and require
    both language files, else raise OcrError naming the missing file(s) and the
    next action — a missing runtime can never look like a successful empty
    scan (Pitfall 4)."""
    tess = _resolve_tessdata(tessdata_dir)
    errors: list[str] = []
    if tess is None:
        errors.append(
            f"OCR is not ready: missing language data file {', '.join(_LANG_FILES)} "
            f"(no tessdata directory resolved; expected {DEFAULT_TESSDATA_DIR}); "
            f"next action: {_NEXT_ACTION}"
        )
    else:
        missing = [str(tess / f) for f in _LANG_FILES if not (tess / f).is_file()]
        if missing:
            errors.append(
                f"OCR is not ready: missing language data file {', '.join(missing)}; "
                f"next action: {_NEXT_ACTION}"
            )
    if errors:
        raise OcrError(errors)
    return tess


def _smoke_ocr(tess: Path, language: str) -> None:
    """One tiny OCR run proving the bundled engine starts on this machine
    (Pattern 3): a blank 24x24 gray pixmap through pdfocr_tobytes. Any failure
    propagates so the diagnostic can name the failing component."""
    pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 24, 24))
    pix.pdfocr_tobytes(compress=True, language=language, tessdata=str(tess))


def ocr_status(tessdata_dir=None) -> dict:
    """Live OCR capability diagnostic (PDF-08, Pattern 3): every call observes
    the machine NOW — pymupdf version, resolved tessdata dir, vie/eng file
    presence, and a smoke OCR only when both language files exist. Missing
    components are reported in `missing` with a next action; the diagnostic
    itself succeeds. No confidence field exists anywhere (Pitfall 5)."""
    tess = _resolve_tessdata(tessdata_dir)
    langs = {
        name.split(".")[0]: bool(tess) and (tess / name).is_file()
        for name in _LANG_FILES
    }
    missing = [name for name in _LANG_FILES if not langs[name.split(".")[0]]]
    status = {
        "engine": _ENGINE,
        "pymupdf_version": pymupdf.__version__,
        "tessdata_dir": str(tess) if tess else None,
        "languages": langs,
        "missing": missing,
        "next_action": (_NEXT_ACTION if missing else None),
    }
    if not missing and tess is not None:
        smoke = {"ran": True, "ok": True, "error": None}
        try:
            _smoke_ocr(tess, DEFAULT_LANGUAGE)
        except Exception as e:  # any engine failure is named, never swallowed
            smoke["ok"] = False
            smoke["error"] = str(e)[:300]
        status["smoke"] = smoke
    return status


def _raster_ocr(raster_page, rect, dpi, language, tessdata):
    """Render ONLY the clip and OCR it in-process. Returns (pixmap, raw words,
    ocr page rect). Never Page.get_textpage_ocr (view-space mismatch on
    rotated pages, Pitfall 1); a runtime failure becomes a named OcrError."""
    pix = raster_page.get_pixmap(clip=rect, dpi=dpi, alpha=False)
    if not pix.width or not pix.height:
        return pix, [], pymupdf.Rect(0, 0, 1, 1)
    try:
        ocr_bytes = pix.pdfocr_tobytes(
            compress=True, language=language, tessdata=tessdata
        )
    except Exception as e:
        raise OcrError(
            [
                f"OCR failed for language {language} with tessdata {tessdata}: "
                f"{e}; next action: {_NEXT_ACTION}"
            ]
        ) from e
    ocr_doc = pymupdf.open("pdf", ocr_bytes)
    try:
        ocr_page = ocr_doc.load_page(0)
        ocr_rect = ocr_page.rect
        raw_words = [w for w in ocr_page.get_text("words") if str(w[4]).strip()]
    finally:
        ocr_doc.close()
    return pix, raw_words, ocr_rect


def ocr_region_words(
    page,
    clip_unrot,
    dpi: int = DEFAULT_DPI,
    language: str = DEFAULT_LANGUAGE,
    tessdata_dir=None,
):
    """OCR one kept-region clip and map the words back into unrotated
    mediabox space (PDF-07, RESEARCH Pattern 1). Returns (words, chain): each
    word is {"text": str, "bbox": [x0, y0, x1, y1] as Decimal strings} and
    chain is the locator.ocr record {dpi, clip_unrotated, view_rect,
    pixmap_px, language, tessdata_dir, transform}. Rotation 0 rasterises the
    clip directly in unrotated space; a rotated page is OCRed upright from a
    single-page in-memory work copy (remove_rotation, the pymupdf partial-ocr
    formula) and mapped back with page.derotation_matrix — the same matrix
    culvert.derotate_user_rect uses. The source document is never saved."""
    tess = require_ocr(tessdata_dir)
    errors: list[str] = []
    clip = pdfimg._rect(list(clip_unrot), errors, "ocr clip")
    if errors:
        raise OcrError(errors)
    clip_f = pymupdf.Rect(*(float(v) for v in clip))
    rotation = int(page.rotation)
    if rotation:
        temp = pymupdf.open()
        try:
            temp.insert_pdf(page.parent, from_page=page.number, to_page=page.number)
            raster_page = temp.load_page(0)
            raster_page.remove_rotation()
            raster_rect = clip_f * page.rotation_matrix
            pix, raw_words, ocr_rect = _raster_ocr(
                raster_page, raster_rect, dpi, language, str(tess)
            )
        finally:
            temp.close()
        back = page.derotation_matrix
        transform = (
            "clip_unrotated -> view via page.rotation_matrix; OCR the upright "
            "raster; view -> unrotated via page.derotation_matrix"
        )
    else:
        raster_page = page
        raster_rect = clip_f
        back = None
        pix, raw_words, ocr_rect = _raster_ocr(
            raster_page, raster_rect, dpi, language, str(tess)
        )
        transform = "identity (rotation 0): the clip raster is already in unrotated space"
    words: list[dict] = []
    if pix.width and pix.height and ocr_rect.width and ocr_rect.height:
        for w in raw_words:
            x0 = raster_rect.x0 + w[0] * (raster_rect.width / ocr_rect.width)
            y0 = raster_rect.y0 + w[1] * (raster_rect.height / ocr_rect.height)
            x1 = raster_rect.x0 + w[2] * (raster_rect.width / ocr_rect.width)
            y1 = raster_rect.y0 + w[3] * (raster_rect.height / ocr_rect.height)
            if back is not None:
                mapped = pymupdf.Rect(x0, y0, x1, y1) * back
                x0, y0, x1, y1 = mapped.x0, mapped.y0, mapped.x1, mapped.y1
            words.append(
                {
                    "text": str(w[4]),
                    "bbox": [
                        str(Decimal(str(x0))),
                        str(Decimal(str(y0))),
                        str(Decimal(str(x1))),
                        str(Decimal(str(y1))),
                    ],
                }
            )
    chain = {
        "dpi": dpi,
        "clip_unrotated": [str(Decimal(str(v))) for v in clip],
        "view_rect": [
            str(Decimal(str(raster_rect.x0))),
            str(Decimal(str(raster_rect.y0))),
            str(Decimal(str(raster_rect.x1))),
            str(Decimal(str(raster_rect.y1))),
        ],
        "pixmap_px": [pix.width, pix.height],
        "language": language,
        "tessdata_dir": str(tess),
        "transform": transform,
    }
    return words, chain