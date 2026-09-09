"""PDF/image ingest (ING-05): pages, region marks, station proposals, Decimal
calibration, candidate vector paths, the engineering transform, overlays, and
the two-step approval tokens. Sources are read-only — every artifact lands
under the run directory and source bytes are never rewritten (D-01, T-07-03).
The host contract (D-16): a work-copy PDF is produced by the AutoCAD host
(plot_pdf to a new run/work file), never by saving the source; pymupdf reads
that copy or a raster scan and is never a live MCP client."""

import csv
import json
import os
import re
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pymupdf

# Decimal Euclidean helper reused from geometry (not copied; D-08).
from kcs_core.area import preview_lobe_candidates
from kcs_core.geometry import _distance
from kcs_core.profile import official_provenance, summary_hash
from kcs_core.result import write_sections, write_summary
from kcs_core.run import sha256_file, verify_sources
from kcs_core.station import Ambiguous, Station, parse_station
from kcs_core.tabular import SeriesMapping, TabularMapping, TableRow, TabularTable

# Documented Antigravity steps behind the PDF/image work copy. A constant, not
# a live MCP client (host/core split, D-16).
HOST_SEQUENCE = (
    "drawing/open (source DWG, read-only)",
    "drawing/plot_pdf to a new work PDF under run/work (never the source file)",
    "pymupdf.open on that work copy (a raster scan opens the same way)",
)

# Named flattening policy for get_drawings 'c' (Bézier) items: each curve
# segment becomes BEZIER_STEPS straight samples. Recorded on the summary; user
# picks are never smoothed (D-09, RESEARCH Pitfall 4).
BEZIER_STEPS = 16

# Raster suffixes pymupdf opens as image documents (registered in run.py, T-07-05).
IMAGE_SUFFIXES = ("png", "jpg", "jpeg", "tif", "tiff")


class PdfImgError(Exception):
    """Named aggregate error (cad.CadError shape); .errors drives _error_envelope."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


# ---------------------------------------------------------------------------
# guards and small helpers
# ---------------------------------------------------------------------------


def require_run_artifact(run_dir: Path, path: Path) -> Path:
    """Hash-guard the recorded sources, then confirm the artifact path resolves
    under the run directory (T-07-04; cad.require_working_dxf shape)."""
    errors: list[str] = []
    status = verify_sources(run_dir)
    if status != "active":
        errors.append(f"run is {status}; refusing to touch run artifacts")
    resolved = Path(path).resolve()
    run_root = Path(run_dir).resolve()
    if not resolved.is_relative_to(run_root):
        errors.append(f"run artifact must live under the run directory: {path}")
    if errors:
        raise PdfImgError(errors)
    return resolved


def require_recorded_source(run_dir: Path, src) -> Path:
    """A document opener may only touch a recorded run.json source (WR-02,
    T-08-02): verify_sources must be active (same wording as
    require_run_artifact), then the resolved, normcased path must be one of the
    manifest's sources[].path. An unrecorded file can never feed quantities —
    the aggregate error names the path and the next action. Returns the
    resolved path every artifact "source" field stores."""
    errors: list[str] = []
    status = verify_sources(run_dir)
    if status != "active":
        errors.append(f"run is {status}; refusing to touch run artifacts")
    resolved = Path(src).resolve()
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    recorded = {os.path.normcase(str(rec.get("path"))) for rec in manifest.get("sources", [])}
    if os.path.normcase(str(resolved)) not in recorded:
        errors.append(
            f"source {src} is not a recorded run source; register it with "
            "kcs start (hash-guarded, read-only) first (D-08)"
        )
    if errors:
        raise PdfImgError(errors)
    return resolved


def _dec(value, errors: list[str], label: str) -> Decimal | None:
    """Decimal(str(value)) or a named error — never Decimal(float) (D-05)."""
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        errors.append(f"{label} must be a Decimal-convertible number: {value!r}")
        return None
    return d


def _rect(values, errors: list[str], label: str) -> list[Decimal] | None:
    if values is None or len(values) != 4:
        errors.append(f"{label} must be a 4-number rectangle (xmin,ymin,xmax,ymax)")
        return None
    rect = []
    for v in values:
        d = _dec(v, errors, f"{label} coordinate")
        if d is None:
            return None
        rect.append(d)
    return rect


def _point(pair, errors: list[str], label: str) -> tuple[Decimal, Decimal] | None:
    if pair is None or len(pair) != 2:
        errors.append(f"{label} must be an (x, y) pair in declared page space")
        return None
    x = _dec(pair[0], errors, f"{label} x")
    y = _dec(pair[1], errors, f"{label} y")
    if x is None or y is None:
        return None
    return (x, y)


def _inside(p: tuple[Decimal, Decimal], rect: list[Decimal]) -> bool:
    return rect[0] <= p[0] <= rect[2] and rect[1] <= p[1] <= rect[3]


def _page_rect(src: Path, page: int, errors: list[str]) -> tuple[float, float] | None:
    """(width, height) of one page in declared page space (page.rect)."""
    try:
        doc = pymupdf.open(src)
    except (RuntimeError, ValueError) as e:
        errors.append(f"cannot open source {src}: {e}")
        return None
    try:
        if page < 0 or page >= doc.page_count:
            errors.append(f"page {page} out of range: {src} has {doc.page_count} page(s)")
            return None
        rect = doc[page].rect
        return (rect.width, rect.height)
    finally:
        doc.close()


@contextmanager
def _work_page(src: Path, page: int):
    """(doc, page) of a freshly opened WORK COPY: the source document itself
    when it is a PDF, or an in-memory PDF conversion for raster documents
    (Shape drawing needs a PDF page). The source file is never saved (D-13)."""
    doc = pymupdf.open(src)
    try:
        if doc.is_pdf:
            yield doc, doc[page]
            return
        work = pymupdf.open("pdf", doc.convert_to_pdf())
        try:
            yield work, work[page]
        finally:
            work.close()
    finally:
        doc.close()


def _page_space(src: Path, page: int, errors: list[str]) -> dict:
    """Declared page-space evidence: page.rect always; for raster sources the
    native pixel dimensions and the px/pt factor (D-05, RESEARCH Pitfall 1)."""
    dims = _page_rect(src, page, errors)
    page_space: dict = {}
    if dims is None:
        return page_space
    page_space["page_rect"] = [str(Decimal(str(dims[0]))), str(Decimal(str(dims[1])))]
    if src.suffix.lower().lstrip(".") in IMAGE_SUFFIXES:
        info = pymupdf.Pixmap(str(src))
        w_px, h_px = int(info.width), int(info.height)
        page_space["pixels"] = [w_px, h_px]
        page_space["px_pt_factor"] = str(Decimal(str(dims[0])) / Decimal(w_px))
    return page_space


# ---------------------------------------------------------------------------
# D-01: page list (no get_drawings)
# ---------------------------------------------------------------------------


def list_pages(run_dir: Path, source_path: Path) -> list[dict]:
    """One entry per page (index, page.rect size, word count) plus a thumbnail
    PNG under run/pdf/thumbs. Never calls get_drawings (D-01)."""
    run_dir = Path(run_dir)
    src = require_recorded_source(run_dir, source_path)  # WR-02: recorded only
    thumbs_dir = run_dir / "pdf" / "thumbs"
    pages_json = run_dir / "pdf" / "pages.json"
    doc = pymupdf.open(src)
    pages: list[dict] = []
    try:
        for n, page in enumerate(doc):
            rect = page.rect
            words = page.get_text("words")
            pages.append(
                {
                    "page": n,
                    "width": str(Decimal(str(rect.width))),
                    "height": str(Decimal(str(rect.height))),
                    "word_count": len(words),
                }
            )
            thumb = thumbs_dir / f"page-{n}.png"
            require_run_artifact(run_dir, thumb)
            thumb.parent.mkdir(parents=True, exist_ok=True)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(0.5, 0.5), alpha=False)
            thumb.write_bytes(pix.tobytes("png"))
    finally:
        doc.close()
    require_run_artifact(run_dir, run_dir / "pdf" / "pages.json")
    pages_json = run_dir / "pdf" / "pages.json"
    pages_json.parent.mkdir(parents=True, exist_ok=True)
    pages_json.write_text(
        json.dumps({"source": str(src), "pages": pages}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return pages


# ---------------------------------------------------------------------------
# D-02/D-03: region marks and station proposals
# ---------------------------------------------------------------------------


def mark_region(run_dir: Path, source_path: Path, page: int, rect) -> dict:
    """Store the user rectangle in declared page space plus a preview PNG that
    shows the rectangle on a freshly opened copy of the page (D-02). The source
    file is never saved."""
    run_dir = Path(run_dir)
    src = require_recorded_source(run_dir, source_path)  # WR-02: recorded only
    errors: list[str] = []
    r = _rect(rect, errors, "region rect")
    if errors:
        raise PdfImgError(errors)
    regions_dir = run_dir / "pdf" / "regions"
    regions_dir.mkdir(parents=True, exist_ok=True)
    region_id = f"p{page}-r{len(list(regions_dir.glob('*.json'))) + 1}"
    region_json = regions_dir / f"{region_id}.json"
    preview_png = regions_dir / f"{region_id}-preview.png"
    require_run_artifact(run_dir, region_json)
    require_run_artifact(run_dir, preview_png)
    with _work_page(src, page) as (_doc, pg):
        shape = pg.new_shape()
        shape.draw_rect(pymupdf.Rect(float(r[0]), float(r[1]), float(r[2]), float(r[3])))
        shape.finish(color=(1, 0, 0), width=1)
        shape.commit(overlay=True)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
        preview_png.write_bytes(pix.tobytes("png"))
    record = {
        "region_id": region_id,
        "page": page,
        "source": str(src),
        "rect": [str(v) for v in r],
        "preview_png": str(preview_png),
    }
    region_json.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def propose_station(run_dir: Path, source_path: Path, page: int, region: dict) -> dict:
    """Words STRICTLY INSIDE the region are a station PROPOSAL through
    parse_station; the original display string is preserved and nothing is
    approved (D-03). A word is strictly inside when its bbox is contained in
    the rect with inclusive Decimal edges — border/title-block text is never a
    candidate (G-07-1). A title-block chainage range (two Station tokens joined
    by a hyphen-minus, en-dash or em-dash, as separate words or one span) is
    dropped whole: neither endpoint becomes the proposal (G-07-1, D-03), and
    dash adjacency is evaluated inside each pymupdf (block, line) group in
    word_no order, so a 90-degree-rotated range sharing one extracted line is
    dropped even when a (y0,x0) sort interleaves other title-block words
    between its words (G-07-7 condition A). A word proposes identity only when
    it is Km-prefixed or a compact 5-6 digit chainage; leftover bare-int
    numerals are never section identity (G-07-7 condition B). A scan with zero
    words — or a region holding only a range and numerals — leaves original
    None for the user to supply."""
    run_dir = Path(run_dir)
    src = require_recorded_source(run_dir, source_path)  # WR-02: recorded only
    errors: list[str] = []
    rect = _rect((region or {}).get("rect"), errors, "region rect")
    if errors:
        raise PdfImgError(errors)
    doc = pymupdf.open(src)
    try:
        words = doc[page].get_text("words")
    finally:
        doc.close()
    inside = [
        w
        for w in words
        if rect[0] <= Decimal(str(w[0]))
        and Decimal(str(w[2])) <= rect[2]
        and rect[1] <= Decimal(str(w[1]))
        and Decimal(str(w[3])) <= rect[3]
    ]
    ordered = sorted(inside, key=lambda w: (w[1], w[0]))  # display (y0,x0) order
    # pymupdf's own line grouping (block, line) with word_no order drives
    # range detection AND split-label concat: a rotated title-block line's
    # words stay adjacent in word_no even when the (y0,x0) sort interleaves
    # other lines between them (G-07-7 condition A). _range_endpoints rules
    # are unchanged (G-07-1); they run once per group over that group's
    # word_no texts, and the dropped words are unioned back into the flat
    # display order.
    groups: dict[tuple[int, int], list[tuple[int, tuple]]] = {}
    for i, w in enumerate(ordered):
        groups.setdefault((w[5], w[6]), []).append((i, w))
    drop: set[int] = set()
    for members in groups.values():
        by_no = sorted(members, key=lambda m: m[1][7])
        for j in _range_endpoints([w[4] for _, w in by_no]):
            drop.add(by_no[j][0])
    kept = [w[4] for i, w in enumerate(ordered) if i not in drop]
    candidates = list(kept)
    for members in groups.values():
        gkept = [w[4] for i, w in sorted(members, key=lambda m: m[1][7]) if i not in drop]
        candidates.extend(a + b for a, b in zip(gkept, gkept[1:]))  # split labels: "Km30" "+620"
    original = None
    st = None
    for text in candidates:
        res = parse_station(text)
        if isinstance(res, Station) and _word_identity(res.original):
            original, st = res.original, res
            break
    proposal = {
        "page": page,
        "region_id": (region or {}).get("region_id"),
        "original": original,
        "provenance": "words" if original else "none",
        "station": (
            {"original": st.original, "metres": str(st.metres), "canonical_id": st.canonical_id}
            if st
            else None
        ),
    }
    return proposal


# A title-block range joins two Station tokens with a hyphen-minus, en-dash or
# em-dash; neither endpoint is the section identity (G-07-1, D-03).
_RANGE_MARKS = ("-", "–", "—")
_RANGE_SPLIT = re.compile("[-–—]")


def _range_endpoints(texts: list[str]) -> set[int]:
    """Indexes of title-block range tokens to drop from the identity
    candidates: one span holding two or more Station parses split on a dash
    mark, or a Station word whose neighbour strips to a dash mark and whose far
    neighbour is a Station. Both endpoints and the span are dropped whole
    (G-07-1, D-03) — parse_station is never asked to bless a range start."""
    drop: set[int] = set()
    for i, text in enumerate(texts):
        parts = [p for p in _RANGE_SPLIT.split(text) if p.strip()]
        if len(parts) >= 2 and all(isinstance(parse_station(p), Station) for p in parts):
            drop.add(i)
            continue
        if not isinstance(parse_station(text), Station):
            continue
        for near, far in ((i - 1, i - 2), (i + 1, i + 2)):
            if 0 <= far < len(texts) and texts[near].strip() in _RANGE_MARKS:
                if isinstance(parse_station(texts[far]), Station):
                    drop.update((i, far))
    return drop


# Word-proposal identity keep-filter (G-07-7 condition B, D-03): from region
# words, only a Km-prefixed label (Km-plus or Km-compact, case-insensitive) or
# a compact 5-6 digit chainage with optional decimal may propose the section
# station — leftover title-block bare integers (1, 13, 2025) are not section
# identity. parse_station's bare-int grammar itself stays for --station
# (station.py is not modified); NamedPeg and Ambiguous were never Stations.
_IDENTITY_KM = re.compile(r"^Km\s*\d", re.I)
_IDENTITY_COMPACT = re.compile(r"^\d{5,6}([.,]\d+)?$")


def _word_identity(original: str) -> bool:
    return bool(_IDENTITY_KM.match(original) or _IDENTITY_COMPACT.match(original))


def _valid_section_name(section: str) -> bool:
    """A section id is also a filename component under pdf/calibration; path
    separators and traversal are refused before any write or load (T-07-14)."""
    return (
        bool(section)
        and not any(c in section for c in ("/", "\\"))
        and section not in (".", "..")
    )


def normalize_pdf_section_id(page: int, section: str | None, station) -> tuple[str, str | None]:
    """The ONE section id shared by calibrate, approve-calibration and geometry
    (D-03, D-14, G-07-4): pdf-p{page}-{canonical_id} of the parsed station
    original. A bare --section equal to that canonical id is rewritten to the
    derived id with a warning string; a section naming a different canonical or
    a different pdf-p page raises PdfImgError with the mismatch wording geometry
    has always used. With no station original the section is required: an id
    already shaped pdf-p<page>- is kept as-is, anything else is prefixed
    pdf-p{page}- with a warning. Ambiguous and unparseable originals raise with
    geometry's existing wording (D-03)."""
    original = station if isinstance(station, str) else (station or {}).get("original")
    if original:
        res = parse_station(original)
        if isinstance(res, Ambiguous):
            raise PdfImgError(
                [
                    f"station {original} is ambiguous: "
                    + ", ".join(str(i.metres) for i in res.interpretations)
                ]
            )
        if not isinstance(res, Station):
            raise PdfImgError([f"unparseable station text: {original!r}"])
        derived = f"pdf-p{page}-{res.canonical_id}"
        if section is None or section == derived:
            return derived, None
        if section == res.canonical_id:
            return derived, (
                f"--section {section} normalized to the derived section id {derived} (G-07-4)"
            )
        raise PdfImgError(
            [
                f"--section {section} does not match the derived section id {derived} "
                f"for station {original} (D-03)"
            ]
        )
    if not section:
        raise PdfImgError(
            [
                "--section is required: no station text was proposed for this section "
                "(a scan has no words); the user must supply one (D-03)"
            ]
        )
    if not _valid_section_name(section):
        raise PdfImgError([f"--section {section!r} is not a usable section id (D-14)"])
    if re.match(r"pdf-p\d+-", section):
        return section, None
    derived = f"pdf-p{page}-{section}"
    return derived, f"--section {section} prefixed to the derived section id {derived} (G-07-4)"


def resolve_calibration_path(run_dir: Path, section: str) -> Path:
    """The ONE calibration proposal file for a section id (D-14, G-07-4): the
    exact pdf/calibration/{section}.json when present; otherwise a bare
    canonical id (no pdf-p prefix) resolves a unique pdf-p*-{section}.json
    sibling — several matches raise naming them, and none raise the existing
    missing-proposal error."""
    run_dir = Path(run_dir)
    if not _valid_section_name(section):
        raise PdfImgError([f"--section {section!r} is not a usable section id (D-14)"])
    cal_dir = run_dir / "pdf" / "calibration"
    exact = cal_dir / f"{section}.json"
    if exact.exists():
        return exact
    if section.startswith("pdf-p"):
        raise PdfImgError(
            [f"no calibration proposal for section {section}; run kcs pdf --calibrate first"]
        )
    matches = sorted(cal_dir.glob(f"pdf-p*-{section}.json"))
    if len(matches) > 1:
        raise PdfImgError(
            [
                f"section {section} matches several calibration proposals: "
                + ", ".join(m.name for m in matches)
                + " (D-14)"
            ]
        )
    if not matches:
        raise PdfImgError(
            [f"no calibration proposal for section {section}; run kcs pdf --calibrate first"]
        )
    return matches[0]


# ---------------------------------------------------------------------------
# D-05..D-08: Decimal calibration from marked anchors
# ---------------------------------------------------------------------------


def derive_calibration(
    run_dir: Path,
    source_path: Path,
    page: int = 0,
    region=None,
    h_anchors=None,
    real_distance=None,
    v_anchors=None,
    real_delta=None,
    tim=None,
    datum=None,
    datum_elev=None,
) -> dict:
    """Derive and validate one section-local calibration (D-05..D-07). Every
    page coordinate is Decimal(str(...)); s_h and s_v derive ONLY from the
    marked anchors — pixels, page points and DPI are never metres. Any problem
    aggregates into one PdfImgError and nothing is persisted (fail closed)."""
    errors: list[str] = []
    src = require_recorded_source(run_dir, source_path)  # WR-02: recorded only
    rect = _rect(region, errors, "region rect")
    page_space = _page_space(src, page, errors)

    h = _anchor_pair(h_anchors, "horizontal", rect, errors)
    v = _anchor_pair(v_anchors, "vertical", rect, errors)
    tim_pt = _mark_point(tim, "tim", rect, errors)  # required, never substituted (D-06)
    datum_pt = _mark_point(datum, "datum", rect, errors)
    rd = _dec(real_distance, errors, "real_distance")
    rdl = _dec(real_delta, errors, "real_delta")
    de = _dec(datum_elev, errors, "datum_elev")
    if rd is not None and rd <= 0:
        errors.append(f"real_distance must be positive: {rd}")
    if rdl is not None and rdl <= 0:
        errors.append(f"real_delta must be positive: {rdl}")

    s_h = s_v = None
    if h and rd is not None:
        page_dist = _distance(h[0], h[1])  # Euclidean pair distance (RESEARCH Q3)
        if page_dist == 0:
            errors.append(
                "horizontal page distance is zero; no scale may be invented (D-05)"
            )
        else:
            s_h = rd / page_dist
    if v and rdl is not None:
        page_dy = abs(v[1][1] - v[0][1])
        if page_dy == 0:
            errors.append(
                "vertical page delta is zero; no scale may be invented (D-05)"
            )
        else:
            s_v = rdl / page_dy
    if s_h is None or s_v is None or s_h <= 0 or s_v <= 0:
        errors.append(
            "s_h and s_v must be positive Decimal scales derived from marked "
            "anchors (D-05)"
        )
    if errors:
        raise PdfImgError(errors)

    cal = {
        "page": page,
        "region": {"rect": [str(x) for x in rect]},
        "h_anchors": [[str(x), str(y)] for x, y in h],
        "real_distance": str(rd),
        "v_anchors": [[str(x), str(y)] for x, y in v],
        "real_delta": str(rdl),
        "tim": [str(tim_pt[0]), str(tim_pt[1])],
        "datum": [str(datum_pt[0]), str(datum_pt[1])],
        "datum_elev": str(de),
        "s_h": str(s_h),
        "s_v": str(s_v),
        "page_space": page_space,
    }
    return cal


def _anchor_pair(anchors, label: str, rect, errors: list[str]):
    """Two distinct marked anchors inside the section region (D-05, D-07)."""
    if not anchors or len(anchors) != 2:
        errors.append(
            f"{label} anchors are required: two distinct marked points on the "
            f"image/page (D-05); an external document never substitutes a mark (D-08)"
        )
        return None
    pts: list[tuple[Decimal, Decimal]] = []
    for a in anchors:
        p = _point(a, errors, f"{label} anchor")
        if p is None:
            return None
        pts.append(p)
    if rect:
        for p in pts:
            if not _inside(p, rect):
                errors.append(
                    f"{label} anchor {str(p)} lies outside the section region "
                    f"{[str(x) for x in rect]} (D-05, D-07)"
                )
    if pts[0] == pts[1]:
        errors.append(
            f"{label} anchors are coincident; the page distance is zero and no "
            f"default scale may be invented (D-05)"
        )
    return pts


def _mark_point(mark, label: str, rect, errors: list[str]):
    """A required user mark (tim/datum); the crop midpoint is never substituted
    (D-06)."""
    p = _point(mark, errors, f"{label} mark")
    if p is None:
        errors.append(f"the {label} mark is required; it is never inferred from the region (D-06)")
        return None
    if p is not None and rect and not _inside(p, rect):
        errors.append(
            f"the {label} mark {str(p)} lies outside the section region "
            f"{[str(x) for x in rect]} (D-06)"
        )
    return p


# ---------------------------------------------------------------------------
# D-08: external measure evidence (never replaces the image mark, T-07-02)
# ---------------------------------------------------------------------------

# kind -> (anchors key, calibration value key, scale key). The marked anchor
# pair stays mandatory for every kind; the external number only fills the
# value the image cannot show (D-08).
_EXTERNAL_KINDS = {
    "horizontal_distance": ("h_anchors", "real_distance", "s_h"),
    "vertical_delta": ("v_anchors", "real_delta", "s_v"),
}


def _external_value(src: Path, kind: str, errors: list[str]) -> Decimal | None:
    """Read the kind-labelled numeric value from the external document.
    # ponytail: v1 parses label/value text rows (CSV) only; xlsx/cell-locator
    readers would be a Rule-4-scale addition, add when a real dossier needs one."""
    try:
        text = src.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        errors.append(f"cannot read external source {src}: {e}")
        return None
    for row in csv.reader(text.splitlines()):
        if len(row) >= 2 and row[0].strip().lower() == kind.lower():
            return _dec(row[1], errors, f"external {kind} value")
    errors.append(f"no {kind} value row found in external source {src} (D-08)")
    return None


def attach_external_measure(
    run_dir: Path, calibration: dict, source_path: Path, locator, kind: str
) -> dict:
    """A real distance/delta read from ANOTHER identified document is evidence
    beside the marked anchors (D-08): the calibration block gains the external
    value plus evidence.external {path, sha256, locator, kind}. The source must
    already be a recorded run.json source — verify_sources runs before hashing,
    and the file is read-only. Anchors in page space remain mandatory: an
    external number never licenses guessing a blurred point, so a calibration
    without the matching anchor pair fails closed (T-07-02)."""
    errors: list[str] = []
    spec = _EXTERNAL_KINDS.get(kind)
    if spec is None:
        errors.append(f"external measure kind must be one of {sorted(_EXTERNAL_KINDS)}: {kind!r}")
    loc = (locator or "").strip() if isinstance(locator, str) else ""
    if not loc:
        errors.append("locator is required: the page/cell that carries the external value (D-08)")
    if errors:
        raise PdfImgError(errors)
    anchors_key, value_key, scale_key = spec

    run_dir = Path(run_dir)
    src = require_recorded_source(run_dir, source_path)  # hash-guard BEFORE hashing (D-08)
    sha = sha256_file(src)

    cal = dict(calibration or {})
    anchors = cal.get(anchors_key) or []
    if len(anchors) != 2:
        raise PdfImgError(
            [
                f"{kind} evidence still requires the two marked page-space anchors "
                f"({anchors_key}); an external number never substitutes the mark (D-08)"
            ]
        )
    value = _external_value(src, kind, errors)
    if errors:
        raise PdfImgError(errors)
    if value is None or value <= 0:
        raise PdfImgError([f"external {kind} must be a positive Decimal-convertible number"])

    if kind == "horizontal_distance":
        page_dist = _distance(
            (Decimal(str(anchors[0][0])), Decimal(str(anchors[0][1]))),
            (Decimal(str(anchors[1][0])), Decimal(str(anchors[1][1]))),
        )
        if page_dist == 0:
            raise PdfImgError(
                ["coincident anchors give a zero page distance; no scale may be invented (D-05)"]
            )
        cal[scale_key] = str(value / page_dist)
    else:
        page_dy = abs(Decimal(str(anchors[1][1])) - Decimal(str(anchors[0][1])))
        if page_dy == 0:
            raise PdfImgError(
                ["coincident anchors give a zero page distance; no scale may be invented (D-05)"]
            )
        cal[scale_key] = str(value / page_dy)
    cal[value_key] = str(value)
    evidence = dict(cal.get("evidence") or {})
    evidence["external"] = {"path": str(src), "sha256": sha, "locator": loc, "kind": kind}
    cal["evidence"] = evidence
    return cal


# ---------------------------------------------------------------------------
# D-09: candidate vector paths
# ---------------------------------------------------------------------------


def _rect_slug(rect) -> str:
    """The Decimal rect slug embedded in namespaced candidate ids (D-09):
    x{xmin}y{ymin}x{xmax}y{ymax} with every coordinate str(Decimal(str(v))), so
    the same rectangle yields the same slug from int, float, str or Decimal
    callers and two regions can never share one id (D-07, D-09)."""
    labels = ("x", "y", "x", "y")
    return "".join(f"{k}{str(Decimal(str(v)))}" for k, v in zip(labels, rect))


def propose_paths(run_dir: Path, source_path: Path, page: int, rect) -> list[dict]:
    """Candidate paths from get_drawings clipped to the region rect, with ids
    namespaced by the source sha256 prefix, the page, and the Decimal rect
    slug: {sha256_file(source)[:8]}-p{page}-x..y..x..y..-d{index}, the index
    dense over that clip only. Same source+rect+index is stable across
    propose_paths, normalize_to_engineering and render_overlay, so two regions
    on one page never share a handle in compute_section_areas (D-07, D-09).
    Stroke color/style is evidence, never a role (D-09)."""
    src = require_recorded_source(run_dir, source_path)  # WR-02: recorded only
    errors: list[str] = []
    r = _rect(rect, errors, "region rect")
    if errors:
        raise PdfImgError(errors)
    prefix = f"{sha256_file(src)[:8]}-p{page}-{_rect_slug(r)}-d"
    doc = pymupdf.open(src)
    try:
        drawings = doc[page].get_drawings()
    finally:
        doc.close()
    paths: list[dict] = []
    idx = 0
    for d in drawings:
        pts = _drawing_points(d)
        if not pts:
            continue
        if not all(r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3] for p in pts):
            continue  # clip: keep only paths inside the user rectangle (D-02)
        color = d.get("color")
        paths.append(
            {
                "id": f"{prefix}{idx}",
                "points": [[str(x), str(y)] for x, y in pts],
                "closed": bool(d.get("closePath")),
                "color": [str(Decimal(str(c))) for c in color] if color else None,
                "fill": [str(Decimal(str(c))) for c in d["fill"]] if d.get("fill") else None,
                "width": str(Decimal(str(d["width"]))) if d.get("width") is not None else None,
                "type": d.get("type"),
            }
        )
        idx += 1
    return paths


def _drawing_points(d: dict) -> list[tuple[Decimal, Decimal]]:
    """Ordered Decimal page-space points of one get_drawings item list. 'l'
    items keep their endpoints; 'c' items flatten to BEZIER_STEPS samples; 're'
    and 'qu' become their corner rings. Consecutive duplicates are dropped and
    nothing is smoothed (D-09, RESEARCH Pitfall 4)."""
    out: list[tuple[Decimal, Decimal]] = []

    def emit(x, y):
        p = (Decimal(str(x)), Decimal(str(y)))
        if out and out[-1] == p:
            return  # repeated joint
        if len(out) >= 2 and out[-2] == p:
            return  # immediate reversal: pymupdf 1.28 writes stroked lines
            # there-and-back; the reversed trace is the same segment, not
            # extra geometry, and would corrupt the endpoint contract (D-09)
        out.append(p)

    for item in d.get("items", []):
        kind = item[0]
        if kind == "l":
            p1, p2 = item[1], item[2]
            emit(p1.x, p1.y)
            emit(p2.x, p2.y)
        elif kind == "c":
            p0, p1, p2, p3 = item[1], item[2], item[3], item[4]
            for i in range(BEZIER_STEPS + 1):
                t = Decimal(i) / Decimal(BEZIER_STEPS)
                u = Decimal(1) - t
                x = (
                    (u**3) * Decimal(str(p0.x))
                    + Decimal(3) * (u**2) * t * Decimal(str(p1.x))
                    + Decimal(3) * u * (t**2) * Decimal(str(p2.x))
                    + (t**3) * Decimal(str(p3.x))
                )
                y = (
                    (u**3) * Decimal(str(p0.y))
                    + Decimal(3) * (u**2) * t * Decimal(str(p1.y))
                    + Decimal(3) * u * (t**2) * Decimal(str(p2.y))
                    + (t**3) * Decimal(str(p3.y))
                )
                emit(x, y)
        elif kind == "re":
            rect = item[1]
            emit(rect.x0, rect.y0)
            emit(rect.x1, rect.y0)
            emit(rect.x1, rect.y1)
            emit(rect.x0, rect.y1)
            emit(rect.x0, rect.y0)
        elif kind == "qu":
            q = item[1].rect
            emit(q.x0, q.y0)
            emit(q.x1, q.y0)
            emit(q.x1, q.y1)
            emit(q.x0, q.y1)
            emit(q.x0, q.y0)
    return out


# ---------------------------------------------------------------------------
# D-12: fragment joins (no invented vertices, T-07-06)
# ---------------------------------------------------------------------------


def join_path_fragments(path_dicts, ordered_ids) -> dict:
    """Concatenate the picked fragments in the user's explicit id order as ONE
    logical line (D-12). Nothing is inserted between fragments — where two
    fragments do not meet, the gap stays open, is reported in 'gaps', and NO
    points list is returned: concatenating the fragments would hand Shapely an
    invented edge across the gap that could enter quantities (G-07-6, T-07-19).
    Meeting fragments concatenate exactly as picked; the bridge belongs to the
    existing per-location repair propose/accept flow, never to this join."""
    by_id = {p["id"]: p for p in path_dicts or []}
    errors: list[str] = []
    frags = []
    for fid in ordered_ids or []:
        f = by_id.get(fid)
        if f is None:
            errors.append(f"fragment {fid!r} is not a candidate path")
        else:
            frags.append(f)
    if errors:
        raise PdfImgError(errors)
    if not frags:
        raise PdfImgError(["no fragment ids given"])
    gaps = []
    for a, b in zip(frags, frags[1:]):
        end = (Decimal(str(a["points"][-1][0])), Decimal(str(a["points"][-1][1])))
        start = (Decimal(str(b["points"][0][0])), Decimal(str(b["points"][0][1])))
        if end != start:
            gaps.append(f"{a['id']}->{b['id']}: {str(end)} does not meet {str(start)}")
    points: list[tuple[Decimal, Decimal]] = []
    if not gaps:  # G-07-6: a gapped join returns no polyline at all
        for f in frags:
            points.extend((Decimal(str(x)), Decimal(str(y))) for x, y in f["points"])
    return {
        "id": "join:" + "+".join(str(i) for i in ordered_ids),
        "points": [[str(x), str(y)] for x, y in points],
        "closed": all(bool(f.get("closed")) for f in frags),
        "fragments": [str(i) for i in ordered_ids],
        "gaps": gaps,
    }


# ---------------------------------------------------------------------------
# D-13/D-14: engineering normalization, overlays, tokens
# ---------------------------------------------------------------------------


def _k_regions_from_boundary(canonical_id: str, handles: list[str]) -> list[dict]:
    """G-07-5 (D-09): the ONE k-boundary role maps onto the kernel's k_regions
    classes — a k95 and a k98 region sharing the same handles, so
    compute_section_areas builds both kinds from the same picked boundary
    (tests/test_area.py _summary_with_k_region shape). No picks -> no regions."""
    if not handles:
        return []
    return [
        {
            "class": cls,
            "region_id": f"{cls}-{canonical_id}",
            "provenance_text": "k-boundary",
            "suggested_order": [],
            "handles": list(handles),
        }
        for cls in ("k95", "k98")
    ]


def normalize_to_engineering(
    run_dir: Path, source_path: Path, page: int, rect, calibration: dict, picks, station, lobes=None
) -> dict:
    """Normalize picked paths into a CAD-shaped confirmed-summary proposal:
    engineering metres as Decimal strings, transform/page_space evidence,
    calibration + calibration_hash on the summary, section_id
    pdf-p{page}-{canonical_id} (never a CAD sec- collision), units_confirmed
    False until the geometry approval. not_applicable names a role only when
    that role has no picks, and a picked k-boundary writes k_regions (k95 and
    k98 sharing those handles) so compute_section_areas builds the paid kinds
    (D-09, G-07-5). lobe_candidates carries the stable
    centroid-hash lobe proposals (D-13, G-07-2); the optional lobes argument
    confirms a SUBSET of them onto summary lobes — every id must be a
    candidate or PdfImgError names it, and candidates are never auto-confirmed
    (GEO-02, T-07-01). Writes the summary proposal and the sections.json row
    (excluded False; a competing same-canonical section stays a reference
    until select_primary_station, D-04)."""
    run_dir = Path(run_dir)
    src = Path(source_path)
    errors: list[str] = []
    rect_list = _rect(rect, errors, "region rect")
    if errors:
        raise PdfImgError(errors)

    original = (station or {}).get("original") if isinstance(station, dict) else station
    if not original:
        raise PdfImgError(
            ["no station text on the section proposal; the user must supply one (D-03)"]
        )
    st = parse_station(original)
    if isinstance(st, Ambiguous):
        raise PdfImgError(
            [
                f"station {original} is ambiguous: "
                + ", ".join(str(i.metres) for i in st.interpretations)
            ]
        )
    if not isinstance(st, Station):
        raise PdfImgError([f"unparseable station text: {original!r}"])

    try:
        s_h = Decimal(calibration["s_h"])
        s_v = Decimal(calibration["s_v"])
        tim = (Decimal(calibration["tim"][0]), Decimal(calibration["tim"][1]))
        datum_y = Decimal(calibration["datum"][1])
        datum_elev = Decimal(calibration["datum_elev"])
    except (KeyError, InvalidOperation, TypeError, IndexError) as e:
        raise PdfImgError([f"calibration block is not a derived calibration: {e}"])

    # the section id is derived from the parsed station BEFORE resolving picks,
    # so registered drafts for this section can join the candidate map (D-10)
    sid = f"pdf-p{page}-{st.canonical_id}"
    candidates = {p["id"]: p for p in propose_paths(run_dir, src, page, rect_list)}
    # D-10 promote: registered raster drafts join the SAME candidate map, keyed
    # by the host line_id, so the user confirms the proposed points through the
    # ordinary pick row (path_id plus role/confidence). The draft stays
    # untrusted: units_confirmed stays False until the geometry token (D-10,
    # D-14). The entity key {sid}:{line_id} keeps two sections from ever
    # sharing a host line_id in compute_section_areas (D-03, D-09).
    draft_record = _load_raster_draft(run_dir, sid)
    for line_id, cand in _draft_candidates(draft_record, sid, rect_list).items():
        if line_id in candidates:
            raise PdfImgError(
                [
                    f"raster draft line {line_id!r} collides with a vector path id "
                    f"on page {page} (D-10)"
                ]
            )
        candidates[line_id] = cand
    entities: dict[str, dict] = {}
    roles: dict[str, list[str]] = {
        "existing": [],
        "design": [],
        "as-built": [],
        "k-boundary": [],
    }
    closures: list[str] = []
    pick_rows: list[dict] = []
    unresolved: list[dict] = []
    blocked = False  # sticky: ANY non-high pick blocks the section (D-13)
    seen_ids: set[str] = set()
    for pick in picks:
        pid = pick.get("path_id")
        # D-12: several candidate ids may form ONE logical line in the user's
        # explicit order; the fragments are joined without any inserted vertex
        frag_ids = [str(i) for i in pid] if isinstance(pid, list) else [pid]
        frags = []
        for fid in frag_ids:
            cand = candidates.get(fid)
            if cand is None:
                raise PdfImgError([f"picked path {fid!r} is not a candidate on page {page} (D-09)"])
            frags.append(cand)
        cand = frags[0] if len(frags) == 1 else join_path_fragments(frags, frag_ids)
        if cand.get("gaps"):
            # G-07-6: a joined pick with gaps never becomes one entity — the
            # gap strings fail the section closed before any summary is written.
            raise PdfImgError(cand["gaps"])
        line_id = cand["id"]
        for fid in frag_ids:
            if fid in seen_ids:
                raise PdfImgError([f"picked path {fid} appears twice in the picks"])
            seen_ids.add(fid)
        page_pts = [(Decimal(str(x)), Decimal(str(y))) for x, y in cand["points"]]
        eng = [
            {
                "x": str(s_h * (x - tim[0])),
                "y": str(datum_elev + s_v * (datum_y - y)),  # explicit y flip (D-05)
                "bulge": "0",
            }
            for x, y in page_pts
        ]
        entities[line_id] = {
            "dxftype": "pdfpath",
            "layer": None,
            "aci": None,
            "linetype": None,
            "closed": cand["closed"],
            "points": eng,
            "text": None,
            "insert": None,
        }
        role = pick.get("role")
        confidence = pick.get("confidence")
        if role == "closure":
            closures.append(line_id)
        elif role in roles:
            roles[role].append(line_id)
        else:
            raise PdfImgError([f"unknown pick role: {role!r}"])
        if confidence != "high":
            blocked = True
            unresolved.append(
                {
                    "path_id": line_id,
                    "role": role,
                    "reason": f"confidence {confidence!r} is not high",
                }
            )
        pick_rows.append(
            {
                "path_id": line_id,
                "role": role,
                "confidence": confidence,
                "points": cand["points"],
            }
        )

    # G-07-5 (D-09): not_applicable names a role only when it has NO picks; a
    # picked k-boundary emits the k95/k98 regions the kernel walks (D-09).
    not_applicable: dict[str, str] = {}
    if not roles["as-built"]:
        not_applicable["as-built"] = "no as-built line picked on this PDF section"
    if not roles["k-boundary"]:
        not_applicable["k-boundary"] = "no K boundary picked on this PDF section"
    k_regions = _k_regions_from_boundary(st.canonical_id, roles["k-boundary"])
    # D-13/G-07-2: the polygonized lobe proposals of THIS summary, computed on
    # the in-memory roles/closures/entities so proposal and compute share the
    # same centroid-hash ids. Candidates are evidence, never confirmations.
    lobe_candidates = preview_lobe_candidates(
        {
            "section_id": sid,
            "station": {
                "original": st.original,
                "metres": str(st.metres),
                "canonical_id": st.canonical_id,
            },
            "roles": roles,
            "closures": closures,
            "not_applicable": not_applicable,
            "k_regions": k_regions,
            "entities": entities,
            "assignment": {},
        }
    )
    confirmed_lobes: list[str] = []
    if lobes is not None:
        cand_ids = {c["id"] for c in lobe_candidates}
        unknown = [str(x) for x in lobes if str(x) not in cand_ids]
        if unknown:
            raise PdfImgError(
                [
                    f"unknown lobe id(s) for section {sid}: {', '.join(unknown)}; "
                    "confirm only ids listed in lobe_candidates (D-13, G-07-2)"
                ]
            )
        confirmed_lobes = [str(x) for x in lobes]

    summary = {
        "section_id": sid,
        "station": {
            "original": st.original,
            "metres": str(st.metres),
            "canonical_id": st.canonical_id,
        },
        "roles": roles,
        "closures": closures,
        "not_applicable": not_applicable,
        "k_regions": k_regions,
        "units": "metres",
        "units_confirmed": False,  # proposal; op_pdf_geometry_approve sets True (D-14)
        "lobes": confirmed_lobes,
        "lobe_candidates": lobe_candidates,
        "repairs": [],
        "assignment": {},
        "blocked": blocked,
        "entities": entities,
        "source": str(src.resolve()),  # WR-02: identity matches run.json
        "page": page,
        "region": {"rect": [str(x) for x in rect_list]},
        "calibration": calibration,
        "calibration_hash": summary_hash(calibration),
        "transform": {
            "page_space": calibration.get("page_space"),
            "y_flip": True,
            "s_h": calibration["s_h"],
            "s_v": calibration["s_v"],
            "tim": calibration["tim"],
            "datum": calibration["datum"],
        },
        "picks": pick_rows,
        "bezier_steps": BEZIER_STEPS,
        # D-10: keep the untrusted raster-draft provenance on the written
        # summary so 07-04 can project it into the audit pack
        **(
            {
                "raster_draft": _draft_provenance(
                    draft_record.get("drafts"), draft_record.get("proposer")
                )
            }
            if draft_record
            else {}
        ),
        "status_table": _pdf_status_table(
            sid,
            src,
            page,
            calibration,
            station_original=st.original,
            picks=pick_rows,
            unresolved=unresolved,
            lobe_candidates=lobe_candidates,
            lobes=confirmed_lobes,
        ),
        "unresolved": unresolved,
    }
    require_run_artifact(run_dir, run_dir / "summaries" / f"{sid}.json")
    write_summary(run_dir, sid, summary)
    _upsert_section_row(run_dir, summary)
    return summary


def _pdf_status_table(
    section,
    source,
    page,
    cal,
    station_original=None,
    picks=None,
    unresolved=None,
    lobe_candidates=None,
    lobes=None,
) -> dict:
    """The D-13 parameter/status table: every confirmed mark, scale and
    unresolved item as JSON — displayed by CLI/MCP envelopes, not a browser.
    lobe_candidates names the polygonized lobe proposals and lobes the
    confirmed subset (D-13, G-07-2)."""
    return {
        "section": section,
        "source": str(source),
        "page": page,
        "region": cal.get("region"),
        "station_original": station_original,
        "h_anchors": cal.get("h_anchors"),
        "real_distance": cal.get("real_distance"),
        "v_anchors": cal.get("v_anchors"),
        "real_delta": cal.get("real_delta"),
        "s_h": cal.get("s_h"),
        "s_v": cal.get("s_v"),
        "tim": cal.get("tim"),
        "datum_elev": cal.get("datum_elev"),
        "selected_lines": [
            {
                "path_id": p["path_id"],
                "role": p["role"],
                "confidence": p.get("confidence"),
            }
            for p in (picks or [])
        ],
        "lobe_candidates": list(lobe_candidates or []),
        "lobes": list(lobes or []),
        "unresolved": list(unresolved or []),
    }


def _upsert_section_row(run_dir: Path, summary: dict) -> None:
    """Persist/replace the sections.json row for this summary. A second section
    proposing the same canonical station is written excluded True (a reference,
    never a merged total) until select_primary_station names the primary (D-04)."""
    path = run_dir / "sections.json"
    rows = []
    if path.exists():
        rows = json.loads(path.read_text(encoding="utf-8")).get("sections", [])
    sid = summary["section_id"]
    canonical = summary["station"]["canonical_id"]
    competing = any(
        r.get("section_id") != sid
        and (r.get("station") or {}).get("canonical_id") == canonical
        and not r.get("excluded")
        for r in rows
    )
    row = {"section_id": sid, "station": summary["station"], "excluded": competing}
    rows = [r for r in rows if r.get("section_id") != sid] + [row]
    write_sections(run_dir, rows)


def select_primary_station(run_dir: Path, canonical_id: str, section_id: str) -> dict:
    """D-04: the user's explicit primary choice among sections sharing one
    canonical station. The named section becomes the only non-excluded row;
    every other row for that canonical id is written excluded True and keeps
    its summary on disk as a traceable reference. Competing geometry is never
    merged or averaged (T-07-03) — only the primary contributes to
    compute_areas."""
    run_dir = Path(run_dir)
    path = run_dir / "sections.json"
    require_run_artifact(run_dir, path)
    if not path.exists():
        raise PdfImgError(["no sections.json; confirm a PDF section first (D-04)"])
    rows = json.loads(path.read_text(encoding="utf-8")).get("sections", [])
    canonical = str(canonical_id)
    matching = {
        r.get("section_id")
        for r in rows
        if (r.get("station") or {}).get("canonical_id") == canonical
    }
    if section_id not in matching:
        raise PdfImgError(
            [
                f"section {section_id} does not propose canonical station {canonical}; "
                f"competing candidates: {sorted(m for m in matching if m)} (D-04)"
            ]
        )
    excluded = []
    for r in rows:
        if r.get("section_id") == section_id:
            r["excluded"] = False
        elif r.get("section_id") in matching:
            r["excluded"] = True
            excluded.append(r.get("section_id"))
    write_sections(run_dir, rows)
    return {
        "canonical_id": canonical,
        "primary": section_id,
        "excluded": sorted(e for e in excluded if e),
    }


def render_overlay(
    run_dir: Path,
    source_path: Path,
    page: int = 0,
    region=None,
    calibration=None,
    picks=None,
    section_id: str | None = None,
) -> Path:
    """Draw the region rectangle, H/V calibration anchors, tim, datum/elevation
    mark, the offset and elevation axes with left/right direction marks, and
    the picked paths on a freshly opened COPY of the page (D-13, D-06). The
    source file is never saved. With a section_id the file is
    pdf/overlays/{section_id}-overlay.png; otherwise page-{page}-overlay.png."""
    run_dir = Path(run_dir)
    src = require_recorded_source(run_dir, source_path)  # WR-02: recorded only
    out_dir = run_dir / "pdf" / "overlays"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / (
        f"{section_id}-overlay.png" if section_id else f"page-{page}-overlay.png"
    )
    require_run_artifact(run_dir, out)
    cal = calibration or {}
    with _work_page(src, page) as (_doc, pg):
        shape = pg.new_shape()
        if region:
            r = [float(Decimal(str(v))) for v in region]
            shape.draw_rect(pymupdf.Rect(*r))
            shape.finish(color=(1, 0, 0), width=1)
        for anchor in cal.get("h_anchors") or []:
            _draw_mark(shape, anchor, (0, 0, 1))
        for anchor in cal.get("v_anchors") or []:
            _draw_mark(shape, anchor, (0, 0.5, 0))
        tim = cal.get("tim")
        datum = cal.get("datum")
        if tim:
            ty = float(Decimal(str(tim[1])))
            _draw_mark(shape, tim, (1, 0, 1))
            # offset axis through tim with left/right direction arrows (D-06)
            shape.draw_line(pymupdf.Point(20, ty), pymupdf.Point(822, ty))
            shape.finish(color=(1, 0, 1), width=0.5)
            for tip, back in ((822, -12), (20, 12)):
                shape.draw_line(pymupdf.Point(tip + back, ty - 4), pymupdf.Point(tip, ty))
                shape.finish(color=(1, 0, 1), width=0.5)
                shape.draw_line(pymupdf.Point(tip + back, ty + 4), pymupdf.Point(tip, ty))
                shape.finish(color=(1, 0, 1), width=0.5)
        if datum:
            dx, dy = float(Decimal(str(datum[0]))), float(Decimal(str(datum[1])))
            _draw_mark(shape, datum, (0.8, 0.4, 0))
            # elevation axis through the datum mark (D-06)
            shape.draw_line(pymupdf.Point(dx, 20), pymupdf.Point(dx, 575))
            shape.finish(color=(0.8, 0.4, 0), width=0.5)
            pg.insert_text(
                (dx + 4, dy),
                f"datum elev {cal.get('datum_elev', '?')} m",
                fontsize=7,
            )
        if region and picks:
            candidates = {p["id"]: p for p in propose_paths(run_dir, src, page, region)}
            for pick in picks:
                # edited (D-11) and joined (D-12) lines carry their own page
                # points; unedited picks resolve against the candidates
                cand_pts = pick.get("points")
                if not cand_pts:
                    cand = candidates.get(pick.get("path_id"))
                    if not cand:
                        continue
                    cand_pts = cand["points"]
                pts = [
                    pymupdf.Point(float(Decimal(str(x))), float(Decimal(str(y))))
                    for x, y in cand_pts
                ]
                for i in range(1, len(pts)):
                    shape.draw_line(pts[i - 1], pts[i])
                shape.finish(color=(0, 0, 1), width=2)
        shape.commit(overlay=True)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
        out.write_bytes(pix.tobytes("png"))
    return out


def _draw_mark(shape, anchor, color) -> None:
    """A small cross + circle marking one user anchor on the overlay."""
    x = float(Decimal(str(anchor[0])))
    y = float(Decimal(str(anchor[1])))
    shape.draw_circle(pymupdf.Point(x, y), 3)
    shape.finish(color=color, width=1)
    shape.draw_line(pymupdf.Point(x - 5, y), pymupdf.Point(x + 5, y))
    shape.finish(color=color, width=0.5)
    shape.draw_line(pymupdf.Point(x, y - 5), pymupdf.Point(x, y + 5))
    shape.finish(color=color, width=0.5)


# ---------------------------------------------------------------------------
# D-10: untrusted raster drafts (host proposals, T-07-01)
# ---------------------------------------------------------------------------


def _draft_provenance(drafts, proposer) -> dict:
    """Summary-side raster_draft provenance (D-10): who proposed, trusted
    False, and the draft line ids — later rewrites keep it so 07-04 can
    project it into the audit pack."""
    return {
        "proposer": str(proposer or ""),
        "trusted": False,  # a host proposal is not a human approval (D-10)
        "draft_ids": [
            str((d or {}).get("line_id") or f"draft-{i}") for i, d in enumerate(drafts or [])
        ],
    }


def _load_raster_draft(run_dir: Path, section_id: str) -> dict | None:
    path = run_dir / "pdf" / "drafts" / f"{section_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _draft_candidates(draft_record: dict | None, section_id: str, rect) -> dict[str, dict]:
    """Registered raster drafts of one section as pick candidates keyed by the
    host line_id (D-10): the entity key is {section_id}:{line_id} so two
    sections can never share a host line_id in compute_section_areas (D-03).
    Points outside the region fail closed like D-11 edits; nothing here trusts
    the host — the map only makes the proposed points confirmable through the
    ordinary pick row, and units_confirmed stays False until the geometry
    token (D-10, D-14)."""
    if not draft_record:
        return {}
    candidates: dict[str, dict] = {}
    errors: list[str] = []
    for i, d in enumerate(draft_record.get("drafts") or []):
        line_id = str((d or {}).get("line_id") or f"draft-{i}")
        if line_id in candidates:
            errors.append(f"raster draft line {line_id!r} appears twice in section {section_id}")
            continue
        pts: list[tuple[Decimal, Decimal]] = []
        for p in (d or {}).get("points") or []:
            pt = _point(p, errors, f"draft line {line_id} point")
            if pt is None:
                break
            if not _inside(pt, rect):
                errors.append(
                    f"draft line {line_id} point {str(pt)} lies outside the section region "
                    f"{[str(x) for x in rect]} (D-10)"
                )
            pts.append(pt)
        if pts:
            candidates[line_id] = {
                "id": f"{section_id}:{line_id}",
                "points": [[str(x), str(y)] for x, y in pts],
                "closed": bool(d.get("closed")),
            }
    if errors:
        raise PdfImgError(errors)
    return candidates


def register_raster_draft(run_dir: Path, section_id: str, drafts, proposer: str) -> dict:
    """Persist Antigravity-proposed raster point sequences as UNTRUSTED drafts
    (D-10, T-07-01): pdf/drafts/{section_id}.json keeps the raw declared
    page-space points and the proposer string; the same provenance is copied
    onto the section summary (key raster_draft) when one already exists. A
    draft is a proposal, never an approval: no token is appended and compute
    stays refused until a geometry token matches the confirmed overlay
    coordinates. get_drawings is never run on a raster and no OCR/vision
    library is imported — the host proposes, the user confirms."""
    run_dir = Path(run_dir)
    errors: list[str] = []
    if not section_id:
        errors.append("section_id is required for a raster draft")
    name = (proposer or "").strip() if isinstance(proposer, str) else ""
    if not name:
        errors.append("proposer is required: a host proposal records who proposed it (D-10)")
    if not isinstance(drafts, list) or not drafts:
        errors.append("drafts must be a non-empty list of {line_id, points, confidence}")
    else:
        for i, d in enumerate(drafts):
            if not isinstance(d, dict) or not d.get("points"):
                errors.append(f"draft {i} must carry a points list in declared page space")
    if errors:
        raise PdfImgError(errors)

    record = {
        "section": section_id,
        "proposer": name,
        "trusted": False,
        "drafts": drafts,  # raw declared page-space points, never metres (D-05)
    }
    target = run_dir / "pdf" / "drafts" / f"{section_id}.json"
    require_run_artifact(run_dir, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    # copy the provenance onto the current summary too (07-04 projection); the
    # rewrite changes the full hash, so any prior approval token goes stale —
    # correct: the proposal content just changed (D-10, D-14)
    summary_path = run_dir / "summaries" / f"{section_id}.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        summary["raster_draft"] = _draft_provenance(drafts, name)
        write_summary(run_dir, section_id, summary)
    return record


# ---------------------------------------------------------------------------
# D-11: line-point edits (stale-date geometry only)
# ---------------------------------------------------------------------------


def edit_target(summary: dict, role) -> tuple[str | None, str | None]:
    """Resolve the ONE named line for a D-11 edit: a role with exactly one
    picked path, or an explicit path id. A multi-line role needs the explicit
    id — editing "the role" would be ambiguous."""
    name = str(role or "").strip()
    if name in (summary.get("entities") or {}):
        return name, None
    ids = (summary.get("roles") or {}).get(name) or []
    if len(ids) == 1:
        return ids[0], None
    if not ids:
        return None, (
            f"unknown line {role!r}: not a role or path id on section "
            f"{summary.get('section_id')} (D-11)"
        )
    return None, (
        f"role {name!r} has {len(ids)} lines ({', '.join(ids)}); name one path id explicitly (D-11)"
    )


def edit_line_points(run_dir: Path, section_id: str, role: str, points) -> dict:
    """D-11 line-only edit: replace ONE role's page-space points, keep every
    other role, rewrite the summary (new full hash) and render_overlay again.
    Calibration is never rewritten — s_h/s_v/tim/datum and calibration_hash
    are unchanged — and NO geometry token is appended: the previous geometry
    token remains in the append-only ledger but no longer validates against
    the rewritten summary, so compute stays paused until a fresh geometry
    approval (D-11, D-14)."""
    run_dir = Path(run_dir)
    errors: list[str] = []
    path = run_dir / "summaries" / f"{section_id}.json"
    require_run_artifact(run_dir, path)
    if not path.exists():
        raise PdfImgError([f"no summary for section {section_id}; run kcs pdf --geometry first"])
    summary = json.loads(path.read_text(encoding="utf-8"))

    target, err = edit_target(summary, role)
    if err:
        raise PdfImgError([err])

    rect = (summary.get("region") or {}).get("rect")
    rect_d = [Decimal(str(v)) for v in rect] if rect else None
    pts: list[tuple[Decimal, Decimal]] = []
    if not isinstance(points, list) or not points:
        errors.append("points must be a non-empty list of (x, y) page-space pairs")
    else:
        for p in points:
            pt = _point(p, errors, f"{role} point")
            if pt is None:
                break
            if rect_d and not _inside(pt, rect_d):
                errors.append(
                    f"{role} point {str(pt)} lies outside the section region "
                    f"{[str(v) for v in rect_d]} (D-11)"
                )
            pts.append(pt)
    if errors:
        raise PdfImgError(errors)

    cal = summary.get("calibration") or {}
    try:
        s_h = Decimal(cal["s_h"])
        s_v = Decimal(cal["s_v"])
        tim = (Decimal(cal["tim"][0]), Decimal(cal["tim"][1]))
        datum_y = Decimal(cal["datum"][1])
        datum_elev = Decimal(cal["datum_elev"])
    except (KeyError, InvalidOperation, TypeError, IndexError) as e:
        raise PdfImgError([f"summary calibration is not a derived calibration: {e}"])

    # renormalize the edited line through the UNCHANGED calibration (D-11)
    summary["entities"][target] = dict(
        summary["entities"][target],
        points=[
            {
                "x": str(s_h * (x - tim[0])),
                "y": str(datum_elev + s_v * (datum_y - y)),  # explicit y flip (D-05)
                "bulge": "0",
            }
            for x, y in pts
        ],
    )
    page_pts = [[str(x), str(y)] for x, y in pts]
    for row in summary.get("picks") or []:
        if row.get("path_id") == target:
            row["points"] = page_pts  # keep the pick's page-space evidence in sync
    # WR-07: the edited geometry is a fresh proposal — recompute the lobe
    # candidates through the SAME polygonize path the preview and the approve
    # gate use, and drop the stale confirmed list, so a lobe id that no longer
    # exists can never survive the rewrite into the next approval (D-11, G-07-2).
    summary["lobe_candidates"] = preview_lobe_candidates(summary)
    summary["lobes"] = []
    summary["status_table"] = _pdf_status_table(
        section_id,
        summary.get("source"),
        summary.get("page", 0),
        cal,
        station_original=(summary.get("station") or {}).get("original"),
        picks=summary.get("picks"),
        unresolved=summary.get("unresolved"),
        lobe_candidates=summary.get("lobe_candidates"),
        lobes=summary.get("lobes"),
    )
    # the corrected coordinates are a fresh proposal: confirmation is voided
    # until the user re-approves geometry (D-11); the calibration token stays
    # valid because the calibration block is untouched (D-14)
    summary["units_confirmed"] = False
    draft = _load_raster_draft(run_dir, section_id)
    if draft and "raster_draft" not in summary:
        summary["raster_draft"] = _draft_provenance(draft.get("drafts"), draft.get("proposer"))
    # WR-06: render the overlay BEFORE the summary write. If the render raises
    # (require_recorded_source, I/O), the previous summary bytes stay on disk —
    # the caller sees the failure and disk keeps the last approved proposal.
    # The refreshed overlay keeps the section's own name (same as the propose
    # path), so two sections sharing one page never clobber each other and the
    # section overlay from propose is not left stale (D-13); the path is
    # recorded on the persisted summary in the same write.
    overlay = render_overlay(
        run_dir,
        Path(summary["source"]),
        page=int(summary.get("page", 0)),
        region=rect,
        calibration=cal,
        picks=summary.get("picks"),
        section_id=section_id,
    )
    summary["overlay_png"] = str(overlay)
    write_summary(run_dir, section_id, summary)
    return summary


# ---------------------------------------------------------------------------
# two-step approval tokens (D-14)
# ---------------------------------------------------------------------------


def calibration_token(
    section: str, payload: dict, reviewer: str = "human", driver: str = "cli"
) -> dict:
    """D-14 step 1: content-hashed token over the calibration block alone
    (gate pdf_calibration). The reviewer comes from the caller; ops refuses the
    generic 'human' identity before a token is ever written (D-15)."""
    return _pdf_token(section, payload, "pdf_calibration", reviewer, driver)


def geometry_token(
    section: str, payload: dict, reviewer: str = "human", driver: str = "cli"
) -> dict:
    """D-14 step 2: content-hashed token over the FULL summary (calibration and
    calibration_hash included), so a line-only edit stale-dates geometry while a
    calibration edit stale-dates both (D-11, D-14)."""
    return _pdf_token(section, payload, "pdf_geometry", reviewer, driver)


def _pdf_token(section: str, payload: dict, gate: str, reviewer: str, driver: str) -> dict:
    """The row shape classify_decisions reads as current (WR-01): the D-14
    provenance fields are splatted at ROW level exactly like
    lift.section_approval_token / range_approval_token — never nested under an
    official_provenance key. The splat's gate/reviewer overwrite the explicit
    duplicates; PROVENANCE_FIELDS and the classifier are unchanged (D-14)."""
    return {
        "section": section,
        "summary_hash": summary_hash(payload),
        "approved": True,
        "gate": gate,
        "reviewer": reviewer,
        **official_provenance(
            gate,
            f"{gate}_approve",
            f"{gate} approval for section {section}",
            payload,
            reviewer,
            driver=driver,
        ),
    }


# ---------------------------------------------------------------------------
# volume bridge (reconcile._remaining_table precedent; no second formula)
# ---------------------------------------------------------------------------


def pdf_areas_table(run_dir: Path) -> TabularTable:
    """Pack the confirmed approved kind totals from areas.json into a
    TabularTable so calc.compute_aea owns the interval math (QTY-02 reuse)."""
    run_dir = Path(run_dir)
    status = verify_sources(run_dir)
    if status != "active":
        raise PdfImgError([f"run is {status}; refusing to build the PDF areas table"])
    path = run_dir / "areas.json"
    if not path.exists():
        raise PdfImgError(["no areas.json; run kcs areas first"])
    payload = json.loads(path.read_text(encoding="utf-8"))
    sections = payload.get("sections", {})
    order = sorted(sections, key=lambda s: Decimal(sections[s]["station"]["metres"]))
    kinds: list[str] = []
    rows: list[TableRow] = []
    for sid in order:
        sec = sections[sid]
        st = sec["station"]
        areas: dict[str, Decimal] = {}
        for kind, a in sec.get("kinds", {}).items():
            if a.get("status") == "approved" and a.get("total") is not None:
                areas[kind] = Decimal(a["total"])
                if kind not in kinds:
                    kinds.append(kind)
        rows.append(
            TableRow(
                Station(st["original"], Decimal(st["metres"]), st["canonical_id"]),
                areas,
                {},
            )
        )
    mapping = TabularMapping(
        sheet=None,
        station_col="station",
        areas=[SeriesMapping(kind, kind) for kind in kinds],
    )
    return TabularTable(mapping=mapping, rows=rows)
