"""Local OCR runtime for culvert scans (Phase 10, PDF-07, PDF-08, D-09..D-11).

The engine is the Tesseract build bundled inside the pymupdf wheel; the only
per-machine asset is the tessdata folder with vie/eng traineddata files. Scan
ops never install anything, never touch the network and never change
machine-wide env (no setx): a scan op either finds the files (resolve order
below) or raises the named OcrError with the next action kcs ocr --setup.
ocr_setup (10-04, D-09..D-12) is the ONE separate permission-gated
install-support path: a dry-run that never leaves the machine, and a
confirm=True download of exactly two official language data files into the
per-user folder — never a scan-op side effect (D-09).

Clip-OCR pipeline (RESEARCH Pattern 1, probe-verified on this machine
2026-09-13, rotated-page orientation re-probed 2026-09-14): render ONLY the
kept-region clip upright — the page itself at rotation 0, else a single-page
work copy forced to rotation 0 WITHOUT baking (set_rotation(0); the
remove_rotation variant was probed rendering the VIEW orientation, sideways
for unrotated-upright text) — OCR the pixmap in-process via
Pixmap.pdfocr_tobytes, then map the OCR page-points into the same
unrotated_mediabox space the Phase 09 locators use. Page.get_textpage_ocr is
deliberately never called: on a rotated page its bbox lands in view space and
breaks the locator contract. The source document is never saved.
"""

import json
import os
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pymupdf

from kcs_core import pdfimg
from kcs_core.run import sha256_file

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

# D-01 light pass: the whole bounded processing menu. Exactly these ops run on
# a COPY of the rendered clip, recorded verbatim on the pass-2 reading config
# and the sidecar; deskew/denoise/warp do not exist in pymupdf and must never
# be added (D-01/D-02 ceiling; no OpenCV/Pillow).
LIGHT_OPS = ("grayscale", "gamma_1_5")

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


# D-10: the ONLY download source — two language DATA files from the official
# Tesseract org. Never a pip package, never a Tesseract installer, never a
# drawing byte in the request (D-10, T-10-SC).
TESSDATA_FAST_SOURCE = "tesseract-ocr/tessdata_fast"
TESSDATA_FAST_TAG = "tessdata_fast/main"
TESSDATA_FAST = (
    (
        "vie",
        "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/"
        "vie.traineddata",
    ),
    (
        "eng",
        "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/"
        "eng.traineddata",
    ),
)


def ocr_setup(confirm: bool = False, tessdata_dir=None) -> dict:
    """The D-09..D-12 permissioned install-support path (PDF-08) — the ONE
    separate op a scan op can never reach. confirm=False is the dry-run: the
    planned per-user dest, the two official tessdata_fast URLs, the dest paths
    and language names; no network call, no dir created, no traineddata written.
    confirm=True downloads ONLY those two files with stdlib urllib, refuses
    empty payloads before any write, records url/tag/size/sha256/checked_at in
    ocr.json BESIDE the tessdata dir (the per-user parent / ocr.json — never a
    repo file, never run.json) and re-runs ocr_status. No subprocess, no setx,
    no TESSDATA_PREFIX persistence, no admin (D-11): an unwritable dest stops
    with a named error and never retries elsewhere or elevates. The caller
    presents the ocr_trial checkpoint (D-12); this function never picks a page,
    file or run."""
    dest = Path(tessdata_dir) if tessdata_dir else DEFAULT_TESSDATA_DIR
    planned = [
        {
            "lang": lang,
            "url": url,
            "tag": TESSDATA_FAST_TAG,
            "dest_path": str(dest / f"{lang}.traineddata"),
        }
        for lang, url in TESSDATA_FAST
    ]
    if not confirm:
        return {
            "dest": str(dest),
            "languages": [lang for lang, _ in TESSDATA_FAST],
            "files": planned,
            "next_action": "re-run with confirm=true after permission (D-09)",
        }

    def _d11_stop(e: OSError) -> OcrError:
        return OcrError(
            [
                f"tessdata dest {dest} is not writable: {e}; stop; do not "
                "elevate and do not fall back to a machine-wide install "
                "(D-11, T-10-11) — ask for a separate decision"
            ]
        )

    # D-11: the per-user dest must be writable NOW — probe, stop on failure.
    try:
        dest.mkdir(parents=True, exist_ok=True)
        probe = dest / ".kcs-write-probe"
        probe.write_bytes(b"")
        probe.unlink()
    except OSError as e:
        raise _d11_stop(e) from e

    # Fetch everything first: an empty or failed payload writes nothing (the
    # two files land together or not at all).
    fetched: list[tuple[dict, bytes]] = []
    for item in planned:
        with urllib.request.urlopen(item["url"]) as resp:
            payload = resp.read()
        if not payload:
            raise OcrError(
                [
                    f"download from {item['url']} returned 0 bytes; refusing "
                    f"to write {item['dest_path']} (D-10)"
                ]
            )
        fetched.append((item, payload))

    written = []
    try:
        for item, payload in fetched:
            target = Path(item["dest_path"])
            target.write_bytes(payload)
            written.append(
                {
                    "lang": item["lang"],
                    "url": item["url"],
                    "size": len(payload),
                    "sha256": sha256_file(target),
                    "path": str(target),
                }
            )
    except OSError as e:
        raise _d11_stop(e) from e

    record = {
        "schema_version": 1,
        "source": TESSDATA_FAST_SOURCE,
        "tag": TESSDATA_FAST_TAG,
        "files": [
            {k: w[k] for k in ("lang", "url", "size", "sha256")} for w in written
        ],
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
    record_path = dest.parent / "ocr.json"
    record_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {
        "dest": str(dest),
        "record_path": str(record_path),
        "written": written,
        "ocr_status": ocr_status(tessdata_dir=str(dest)),
    }


def _ocr_words(pix, language, tessdata):
    """OCR one pixmap in-process (the OCR half of _raster_ocr): pdfocr_tobytes
    then the words of the one-page OCR PDF. Never Page.get_textpage_ocr
    (view-space mismatch on rotated pages, Pitfall 1)."""
    ocr_bytes = pix.pdfocr_tobytes(compress=True, language=language, tessdata=tessdata)
    ocr_doc = pymupdf.open("pdf", ocr_bytes)
    try:
        ocr_page = ocr_doc.load_page(0)
        ocr_rect = ocr_page.rect
        raw_words = [w for w in ocr_page.get_text("words") if str(w[4]).strip()]
    finally:
        ocr_doc.close()
    return raw_words, ocr_rect


def _raster_ocr(raster_page, rect, dpi, language, tessdata):
    """Render ONLY the clip and OCR it in-process. Returns (pixmap, raw words,
    ocr page rect); a runtime failure becomes a named OcrError."""
    pix = raster_page.get_pixmap(clip=rect, dpi=dpi, alpha=False)
    if not pix.width or not pix.height:
        return pix, [], pymupdf.Rect(0, 0, 1, 1)
    try:
        raw_words, ocr_rect = _ocr_words(pix, language, tessdata)
    except Exception as e:
        raise OcrError(
            [
                f"OCR failed for language {language} with tessdata {tessdata}: "
                f"{e}; next action: {_NEXT_ACTION}"
            ]
        ) from e
    return pix, raw_words, ocr_rect


@contextmanager
def _clip_raster(page, clip_f):
    """Yield (raster_page, raster_rect): the page to render/OCR the clip from —
    the page itself at rotation 0, else a single-page in-memory work copy whose
    rotation is forced to 0 WITHOUT baking (set_rotation(0)), so the clip rect
    and the OCR page coords share the unrotated_mediabox space directly and the
    clip raster shows the text upright as drawn in unrotated content. The
    remove_rotation variant was probed rendering the VIEW orientation (sideways
    for unrotated-upright text — OCR read glyph garbage, probe 2026-09-14), so
    it is never used here. The source document is never saved and the work copy
    lives only inside the with block."""
    if int(page.rotation):
        temp = pymupdf.open()
        try:
            temp.insert_pdf(page.parent, from_page=page.number, to_page=page.number)
            raster_page = temp.load_page(0)
            raster_page.set_rotation(0)
            yield raster_page, clip_f
        finally:
            temp.close()
    else:
        yield page, clip_f


def light_process_copy(pix):
    """The D-01 bounded light pass on a COPY of a rendered clip pixmap:
    grayscale when not already gray, then gamma_with(1.5) — the whole menu is
    LIGHT_OPS. The original pixmap is never mutated, no deskew/denoise/warp
    exists here and no second engine is involved (D-01, D-02)."""
    processed = pymupdf.Pixmap(pix)
    if processed.colorspace is not None and processed.colorspace.n != 1:
        processed = pymupdf.Pixmap(pymupdf.csGRAY, processed)
    processed.gamma_with(1.5)
    return processed


def clip_light_pair(page, clip_unrot, dpi: int = DEFAULT_DPI):
    """Render the kept-region clip ONCE and return (original, light-processed
    copy) — the same clip pixels the OCR passes read, for the D-03 side-by-side
    artifacts. The source document is never saved."""
    errors: list[str] = []
    clip = pdfimg._rect(list(clip_unrot), errors, "ocr clip")
    if errors:
        raise OcrError(errors)
    clip_f = pymupdf.Rect(*(float(v) for v in clip))
    with _clip_raster(page, clip_f) as (raster_page, raster_rect):
        pix1 = raster_page.get_pixmap(clip=raster_rect, dpi=dpi, alpha=False)
    return pix1, light_process_copy(pix1)


def write_region_previews(run_dir, region_id, pix1, pix2, ops, dpi=None) -> dict:
    """Write the D-03 side-by-side run artifacts under run/culvert/ocr/: the
    ORIGINAL clip render beside the light-processed copy plus a small JSON
    sidecar listing the applied ops and both paths. The source PDF is never
    replaced and every path is hash-guarded through require_run_artifact after
    a _valid_section_name check (T-09-06/T-10-07). No confidence field exists
    anywhere (D-07)."""
    rid = str(region_id)
    if not pdfimg._valid_section_name(rid):
        raise OcrError(
            [
                f"invalid region id {rid!r}: path separators and '.'/'..' are "
                "refused before any write under culvert/ocr/ (T-09-06)"
            ]
        )
    out = Path(run_dir) / "culvert" / "ocr"
    pass1 = out / f"{rid}.original.pass1.png"
    pass2 = out / f"{rid}.processed.pass2.png"
    sidecar = out / f"{rid}.json"
    for path in (pass1, pass2, sidecar):
        pdfimg.require_run_artifact(run_dir, path)
    out.mkdir(parents=True, exist_ok=True)
    pass1.write_bytes(pix1.tobytes("png"))
    pass2.write_bytes(pix2.tobytes("png"))
    record = {
        "region_id": rid,
        "ops": [str(o) for o in ops],
        "dpi": dpi,
        "pass1": str(pass1),
        "pass2": str(pass2),
    }
    sidecar.write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return record


def ocr_region_words(
    page,
    clip_unrot,
    dpi: int = DEFAULT_DPI,
    language: str = DEFAULT_LANGUAGE,
    tessdata_dir=None,
    light: bool = False,
):
    """OCR one kept-region clip and return the words in unrotated mediabox
    space (PDF-07, RESEARCH Pattern 1). Returns (words, chain): each word is
    {"text": str, "bbox": [x0, y0, x1, y1] as Decimal strings} and chain is the
    locator.ocr record {dpi, clip_unrotated, view_rect, pixmap_px, language,
    tessdata_dir, transform}. Rotation 0 renders the clip directly in unrotated
    space; a rotated page is OCRed from a single-page in-memory work copy whose
    rotation is forced to 0 without baking (set_rotation(0) — probed 2026-09-14:
    remove_rotation renders the VIEW orientation, sideways for unrotated-upright
    text), so OCR page-points land directly in unrotated space and no
    derotation matrix is applied. With light=True the ONE D-01 light pass
    runs: the clip is processed on a COPY (LIGHT_OPS) and THAT copy is OCRed —
    exactly one extra pass, never a loop or a deskew (D-01, D-02). The source
    document is never saved."""
    tess = require_ocr(tessdata_dir)
    errors: list[str] = []
    clip = pdfimg._rect(list(clip_unrot), errors, "ocr clip")
    if errors:
        raise OcrError(errors)
    clip_f = pymupdf.Rect(*(float(v) for v in clip))
    rotated = bool(int(page.rotation))
    with _clip_raster(page, clip_f) as (raster_page, raster_rect):
        pix, raw_words, ocr_rect = _raster_ocr(
            raster_page, raster_rect, dpi, language, str(tess)
        )
        if light and pix.width and pix.height:
            # D-02: exactly one extra pass on the processed copy — never a loop
            pix = light_process_copy(pix)
            try:
                raw_words, ocr_rect = _ocr_words(pix, language, str(tess))
            except Exception as e:
                raise OcrError(
                    [
                        f"OCR failed for language {language} with tessdata "
                        f"{tess}: {e}; next action: {_NEXT_ACTION}"
                    ]
                ) from e
    # The clip raster is always rendered in unrotated space (rotation-0 page or
    # a set_rotation(0) work copy), so OCR page-points map straight into the
    # unrotated_mediabox space the Phase 09 locators use — no derotation matrix.
    transform = (
        "identity: the clip raster is rendered in unrotated space"
        + (" via a single-page set_rotation(0) work copy" if rotated else "")
    )
    if light:
        transform += "; D-01 light pass on a copy: " + ", ".join(LIGHT_OPS)
    words: list[dict] = []
    if pix.width and pix.height and ocr_rect.width and ocr_rect.height:
        for w in raw_words:
            x0 = raster_rect.x0 + w[0] * (raster_rect.width / ocr_rect.width)
            y0 = raster_rect.y0 + w[1] * (raster_rect.height / ocr_rect.height)
            x1 = raster_rect.x0 + w[2] * (raster_rect.width / ocr_rect.width)
            y1 = raster_rect.y0 + w[3] * (raster_rect.height / ocr_rect.height)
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
    if light:
        chain["ops"] = list(LIGHT_OPS)
    return words, chain