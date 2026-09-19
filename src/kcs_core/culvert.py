"""Culvert evidence proposals (Phase 09, ING-07, MAP-05, MAP-06).

Raw tokens from vector PDF text become per-word proposal JSONs with locators
in unrotated mediabox space. Nothing here approves, recalibrates or routes
numbers through the nền tim/datum/AEA helpers (PDF-06, D-13): a culvert
proposal is evidence, not a quantity."""

import json
import re
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from pathlib import Path

import openpyxl
import pymupdf
from openpyxl.formula.tokenizer import Tokenizer

from kcs_core import ocrimg, pdfimg
from kcs_core.pdfimg import PdfImgError
from kcs_core.profile import official_provenance, summary_hash, token_valid
from kcs_core.run import sha256_file

LOCATOR_SPACE = "unrotated_mediabox"

# scope.json component keys (D-02); audit.py hashes one token per component
# slice and op_pending lists every unconfirmed component (D-04).
SCOPE_COMPONENTS = ("body", "headwall", "lining", "joint", "unclassified")

# Proposal-only bucketing keywords (D-02): grouping never sums, merges or
# resolves contradictions — an unlabelled page/sheet lands in unclassified.
_COMPONENT_KEYWORDS = {
    "body": ("than cong", "thân cống", "body"),
    "headwall": ("dau cong", "đầu cống", "headwall"),
    "lining": ("gia co", "gia cố", "lop lot", "lớp lót", "lining"),
    "joint": ("moi noi", "mối nối", "joint"),
}
# Foreign/leftover identity markers (D-01, PDF-03): evidence strings, never
# auto-scope. "KM122" is this project's identity; DG122 marks and the 2x2x2
# leftover sheet identity stay visible as suspect instead of being dropped.
_FOREIGN_MARKERS = ("dg122", "2x2x2")

_NUMERIC = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
# PDF-09/D-07 closed uncertainty reasons (Phase 10): a disagreement between the
# two observed passes, a replacement char in a reading, a numeric-like token
# with no unit token anywhere in the cluster, or nothing read after the light
# pass. column_alignment waits for the grid plan (10-03). Never a numeric
# confidence — the backend exposes none (Pitfall 5).
_UNCERTAINTY_REASONS = (
    "pass1_pass2_differ",
    "ocr_char_unclear",
    "missing_unit",
    "source_unclear",
)
_UNIT_TOKENS = {"mm", "cm", "m", "km", "kg", "tấn", "t", "m2", "m3", "m²", "m³"}


def _has_unit_token(texts) -> bool:
    """True when any whitespace-split token of the cluster texts is a unit
    (PDF-09 missing_unit check; token-level, so a station like Km30+087 is
    never a unit)."""
    for text in texts:
        for token in re.split(r"[\s,;:]+", str(text).strip()):
            if token.strip("().[]\"'").lower() in _UNIT_TOKENS:
                return True
    return False
# records (a pdf field and an xlsx cell may share one id); it is never an
# approval and never chooses a winner between the two values.
_PATCH_KEYS = ("value", "raw", "status", "conflict_group")


class CulvertError(Exception):
    """Named aggregate error (PdfImgError shape); .errors drives _error_envelope."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def derotate_user_rect(page, rect) -> list[Decimal]:
    """A rect taken from the rendered (rotated) view is mapped into the
    unrotated mediabox space get_text("words") reports before containment
    (RESEARCH Pattern 4). Decimal(str()) coords, never float arithmetic (D-05)."""
    unrot = pymupdf.Rect(*(float(v) for v in rect)) * page.derotation_matrix
    return [
        Decimal(str(unrot.x0)),
        Decimal(str(unrot.y0)),
        Decimal(str(unrot.x1)),
        Decimal(str(unrot.y1)),
    ]


def _decimal_str(token) -> str | None:
    """Decimal string for a plain numeric token, else None (D-03)."""
    text = str(token).strip()
    if not _NUMERIC.fullmatch(text):
        return None
    try:
        return str(Decimal(text))
    except InvalidOperation:
        return None


def _proposal_path(run_dir: Path, evidence_id: str) -> Path:
    if not pdfimg._valid_section_name(str(evidence_id)):
        raise CulvertError(
            [
                f"invalid evidence id {evidence_id!r}: path separators and '.'/'..' "
                "are refused before any write under proposals/ (T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "proposals" / f"{evidence_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path


def load_proposal(run_dir: Path, evidence_id: str) -> dict:
    """One persisted proposal, refusing an unknown id by naming candidates."""
    run_dir = Path(run_dir)
    if not evidence_id:
        raise CulvertError(["--evidence-id is required for culvert proposal ops"])
    path = _proposal_path(run_dir, evidence_id)
    if not path.exists():
        candidates = sorted(p.stem for p in path.parent.glob("*.json"))
        raise CulvertError(
            [
                f"no culvert proposal {evidence_id}; proposals: "
                + (", ".join(candidates) or "none")
            ]
        )
    return json.loads(path.read_text(encoding="utf-8"))


def propose_fields(run_dir: Path, source, page: int = 0, rect=None, region_id=None) -> list[dict]:
    """One evidence proposal per pymupdf word contained in the caller rect
    (D-03): the raw token stays verbatim, numeric tokens also carry a Decimal
    string, and the locator declares unrotated mediabox space. A caller rect is
    RENDER space and is always derotated first; a region_id (alternative to a
    rect) loads a KEPT region's stored rect_unrotated — proposed, pending and
    dropped regions refuse (D-03) — and every proposal then carries cluster_id
    plus the preview_png path with the cluster view JSON written beside the
    region (D-07). Missing rect AND region_id is a named CulvertError; an empty
    contained-word list stays a valid proposal (fields []). The source is never
    saved and nothing is approved here (D-11)."""
    run_dir = Path(run_dir)
    region = None
    if region_id not in (None, ""):
        region = load_region(run_dir, str(region_id))
        status = str(region.get("status") or "proposed")
        if status != "kept":
            raise CulvertError(
                [
                    f"region {region_id} status is {status}; extract via region_id "
                    "requires a kept region (D-03)"
                ]
            )
        stored_src = Path(str(region.get("source") or ""))
        if source is not None and Path(source).resolve() != stored_src.resolve():
            raise CulvertError([f"region {region_id} belongs to {stored_src}, not {source}"])
        source = stored_src
        page = int(region.get("page") or 0)
        rect = region.get("rect_unrotated")
        if not rect:
            raise CulvertError([f"region {region_id} has no rect_unrotated"])
    elif rect is None:
        raise CulvertError(
            [
                "missing rect and missing region_id: one of them is required to "
                "propose culvert fields (D-03)"
            ]
        )
    if source is None:
        raise CulvertError(["missing source: a recorded PDF source path is required"])
    src = pdfimg.require_recorded_source(run_dir, Path(source))  # WR-02: recorded only
    errors: list[str] = []
    r = pdfimg._rect(rect, errors, "culvert rect")
    if errors:
        raise PdfImgError(errors)
    sha = sha256_file(src)
    from_region = region is not None
    drawing_count = 0
    doc = pymupdf.open(src)
    try:
        pg = doc[page]
        if from_region:
            # the stored rect_unrotated is already in word space (PDF-04):
            # derotating a second time would move it
            unrot = list(r)
        else:
            unrot = derotate_user_rect(pg, r)
        words = pg.get_text("words")
        mediabox = [
            str(Decimal(str(v)))
            for v in (pg.mediabox.x0, pg.mediabox.y0, pg.mediabox.x1, pg.mediabox.y1)
        ]
        cropbox = [
            str(Decimal(str(v)))
            for v in (pg.cropbox.x0, pg.cropbox.y0, pg.cropbox.x1, pg.cropbox.y1)
        ]
        rotation = int(pg.rotation)
        inside = [
            w
            for w in words
            if unrot[0] <= Decimal(str(w[0]))
            and Decimal(str(w[2])) <= unrot[2]
            and unrot[1] <= Decimal(str(w[1]))
            and Decimal(str(w[3])) <= unrot[3]
        ]
        if from_region:
            # D-07: how much drawn content sits in the clip — the operator sees
            # the region, not a glyph crop
            drawing_count = sum(
                1
                for d in pg.get_drawings()
                if unrot[0] <= Decimal(str(d["rect"].x0))
                and Decimal(str(d["rect"].x1)) <= unrot[2]
                and unrot[1] <= Decimal(str(d["rect"].y0))
                and Decimal(str(d["rect"].y1)) <= unrot[3]
            )
    finally:
        doc.close()
    records: list[dict] = []
    for n, w in enumerate(inside, start=1):
        evidence_id = f"{sha[:8]}-p{page}-{n}"
        locator = {
            "source": str(src),
            "sha256": sha,
            "page": page,
            "space": LOCATOR_SPACE,
            "rotation": rotation,
            "mediabox": mediabox,
            "cropbox": cropbox,
            "bbox": [str(Decimal(str(w[0]))), str(Decimal(str(w[1]))), str(Decimal(str(w[2]))), str(Decimal(str(w[3])))],
        }
        raw = str(w[4])
        value = _decimal_str(raw)
        record = {
            "evidence_id": evidence_id,
            "raw": raw,
            "value": value,
            "locator": locator,
            "status": "proposed",
            "extractor_original": {
                "raw": raw,
                "value": value,
                "locator": dict(locator),
            },
        }
        if from_region:
            record["cluster_id"] = region.get("region_id")
            record["preview_png"] = region.get("preview_png")
        target = _proposal_path(run_dir, evidence_id)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        records.append(record)
    if from_region:
        cluster = {
            "cluster_id": region.get("region_id"),
            "region_id": region.get("region_id"),
            "preview_png": region.get("preview_png"),
            "source": str(src),
            "sha256": sha,
            "page": page,
            "space": LOCATOR_SPACE,
            "drawing_count": drawing_count,
            "words": [
                {
                    "field_id": rec["evidence_id"],
                    "raw": rec["raw"],
                    "value": rec["value"],
                    "locator": rec["locator"],
                    "cluster_id": rec["cluster_id"],
                }
                for rec in records
            ],
        }
        cluster_path = run_dir / "culvert" / "regions" / f"{region.get('region_id')}.cluster.json"
        pdfimg.require_run_artifact(run_dir, cluster_path)
        cluster_path.write_text(
            json.dumps(cluster, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return records


def propose_fields_ocr(
    run_dir: Path, region_id, tessdata_dir=None, dpi=None, light: bool = False
) -> list[dict]:
    """One OCR proposal per word recognised inside a KEPT region (PDF-07): the
    Phase 09 proposal record gains method "ocr", the observed readings and the
    locator.ocr transform chain; extractor_original copies the PASS-1
    raw/value/locator before any edit, so a later pick or typed correction is
    never rewritten into extractor success (D-05, D-08) — picking a pass-2
    reading is an edit through the existing PATCH_KEYS, not extractor success.
    Words come from ocrimg.ocr_region_words (clip render -> bundled Tesseract
    -> mapped back to unrotated mediabox space); require_ocr runs FIRST so a
    missing runtime is a named OcrError, never a successful empty scan (PDF-08,
    Pitfall 4). With light=True the ONE D-01 light pass runs: exactly one
    light_process_copy + one extra ocr_region_words call on the processed copy
    (D-02 — never a loop, never a deskew); the pass-2 text joins readings[] and
    the disagreement is recorded as closed uncertainty reasons — never a
    zero-fill, a neighbour copy or a third invented reading (PDF-09, D-05,
    D-07). The original/processed clip pair plus the ops sidecar are written
    under run/culvert/ocr/ (D-03). An empty word list after a successful OCR
    run stays a valid empty result. The source is never saved and nothing is
    approved here (D-03, D-11)."""
    run_dir = Path(run_dir)
    if not region_id:
        raise CulvertError(["--region-id is required for culvert OCR extract (D-03)"])
    region = load_region(run_dir, str(region_id))
    status = str(region.get("status") or "proposed")
    if status != "kept":
        raise CulvertError(
            [
                f"region {region_id} status is {status}; OCR extract via region_id "
                "requires a kept region (D-03)"
            ]
        )
    src = pdfimg.require_recorded_source(run_dir, Path(str(region.get("source") or "")))
    page = int(region.get("page") or 0)
    rect = region.get("rect_unrotated")
    if not rect:
        raise CulvertError([f"region {region_id} has no rect_unrotated"])
    d = int(dpi) if dpi else ocrimg.DEFAULT_DPI
    ocrimg.require_ocr(tessdata_dir)
    sha = sha256_file(src)
    doc = pymupdf.open(src)
    try:
        pg = doc[page]
        words, chain = ocrimg.ocr_region_words(
            pg, rect, dpi=d, language=ocrimg.DEFAULT_LANGUAGE, tessdata_dir=tessdata_dir
        )
        words2: list[dict] = []
        if light:
            # D-01/D-02: exactly ONE light pass — the second ocr_region_words
            # call reads the processed COPY; no loop, no third reading.
            words2, _chain2 = ocrimg.ocr_region_words(
                pg,
                rect,
                dpi=d,
                language=ocrimg.DEFAULT_LANGUAGE,
                tessdata_dir=tessdata_dir,
                light=True,
            )
            # D-03: original clip beside the processed copy + ops sidecar
            # under run/culvert/ocr/ — the engineer sees what pass 2 changed
            ocrimg.write_region_previews(
                run_dir,
                str(region_id),
                *ocrimg.clip_light_pair(pg, rect, d),
                list(ocrimg.LIGHT_OPS),
                dpi=d,
            )
        mediabox = [
            str(Decimal(str(v)))
            for v in (pg.mediabox.x0, pg.mediabox.y0, pg.mediabox.x1, pg.mediabox.y1)
        ]
        cropbox = [
            str(Decimal(str(v)))
            for v in (pg.cropbox.x0, pg.cropbox.y0, pg.cropbox.x1, pg.cropbox.y1)
        ]
        rotation = int(pg.rotation)
    finally:
        doc.close()
    has_unit = _has_unit_token([w["text"] for w in words] + [w["text"] for w in words2])
    records: list[dict] = []
    for n, w in enumerate(words, start=1):
        evidence_id = f"{sha[:8]}-p{page}-ocr{n}"
        locator = {
            "source": str(src),
            "sha256": sha,
            "page": page,
            "space": LOCATOR_SPACE,
            "rotation": rotation,
            "mediabox": mediabox,
            "cropbox": cropbox,
            "bbox": list(w["bbox"]),
            "ocr": chain,
        }
        raw = str(w["text"])
        value = _decimal_str(raw)
        readings = [{"pass": 1, "text": raw, "config": {"dpi": d, "ops": []}}]
        uncertainty: list[str] = []
        text2 = ""
        if light:
            if not words2:
                # the extra pass read nothing — keep the pass-1 proposals and
                # name the reason; never loop again and never fill (D-02)
                uncertainty.append("source_unclear")
            elif n <= len(words2):
                text2 = str(words2[n - 1]["text"])
                if text2 != raw:
                    uncertainty.append("pass1_pass2_differ")
            if chr(0xFFFD) in raw or chr(0xFFFD) in text2:
                uncertainty.append("ocr_char_unclear")
            if value is not None and not has_unit:
                uncertainty.append("missing_unit")
        if text2:
            readings.append(
                {
                    "pass": 2,
                    "text": text2,
                    "config": {"dpi": d, "ops": list(ocrimg.LIGHT_OPS)},
                }
            )
        record = {
            "evidence_id": evidence_id,
            "method": "ocr",
            "raw": raw,
            "value": value,
            "locator": locator,
            "status": "proposed",
            "cluster_id": region.get("region_id"),
            "preview_png": region.get("preview_png"),
            "extractor_original": {
                "raw": raw,
                "value": value,
                "locator": dict(locator),
            },
            "readings": readings,
        }
        if uncertainty:
            record["uncertainty"] = uncertainty
        target = _proposal_path(run_dir, evidence_id)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        records.append(record)
    return records


def _ocr_artifact_path(run_dir: Path, name: str) -> Path:
    """culvert/ocr/<name>, refusing traversal-shaped ids before any path is
    built and hash-guarding the run (T-09-06, T-10-07; _proposal_path shape)."""
    if not pdfimg._valid_section_name(str(name)):
        raise CulvertError(
            [
                f"invalid ocr artifact name {name!r}: path separators and "
                "'.'/'..' are refused before any write under culvert/ocr/ "
                "(T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "ocr" / name
    pdfimg.require_run_artifact(run_dir, path)
    return path


def propose_ocr_switch(run_dir: Path, region_id) -> dict:
    """D-04 ask-first vector->OCR switch (PDF-09, T-10-D04): read the VECTOR
    words of a KEPT region; when any contained word carries the replacement
    char chr(0xFFFD) (an unmapped CID — the inventory text_encoding
    raw_unconfirmed case), write run/culvert/ocr/{region_id}.switch.json
    naming method_from vector / method_to ocr plus the offending words, and
    WAIT: the caller asks the user before any OCR runs. The switch op never
    calls ocr_region_words (no OCR inside the switch), never rewrites the
    source and never becomes an approve gate or an automatic fallback (D-04) —
    the checkpoint pointing at `kcs culvert --ocr-propose` is the ask."""
    run_dir = Path(run_dir)
    if not region_id:
        raise CulvertError(["--region-id is required for the OCR switch ask (D-04)"])
    region = load_region(run_dir, str(region_id))
    status = str(region.get("status") or "proposed")
    if status != "kept":
        raise CulvertError(
            [
                f"region {region_id} status is {status}; the OCR switch ask via "
                "region_id requires a kept region (D-03, D-04)"
            ]
        )
    src = pdfimg.require_recorded_source(run_dir, Path(str(region.get("source") or "")))
    page = int(region.get("page") or 0)
    rect = region.get("rect_unrotated")
    if not rect:
        raise CulvertError([f"region {region_id} has no rect_unrotated"])
    sha = sha256_file(src)
    doc = pymupdf.open(src)
    try:
        pg = doc[page]
        # the stored rect_unrotated is already in word space (PDF-04); the same
        # full-containment rule as propose_fields picks the region's words
        inside = [
            w
            for w in pg.get_text("words")
            if Decimal(str(rect[0])) <= Decimal(str(w[0]))
            and Decimal(str(w[2])) <= Decimal(str(rect[2]))
            and Decimal(str(rect[1])) <= Decimal(str(w[1]))
            and Decimal(str(w[3])) <= Decimal(str(rect[3]))
        ]
        bad = [w for w in inside if chr(0xFFFD) in str(w[4])]
    finally:
        doc.close()
    record = {
        "region_id": str(region_id),
        "method_from": "vector",
        "method_to": "ocr",
        "status": "proposed" if bad else "none",
        "source": str(src),
        "sha256": sha,
        "page": page,
        "space": LOCATOR_SPACE,
        "words": [
            {
                "raw": str(w[4]),
                "bbox": [
                    str(Decimal(str(w[0]))),
                    str(Decimal(str(w[1]))),
                    str(Decimal(str(w[2]))),
                    str(Decimal(str(w[3]))),
                ],
            }
            for w in bad
        ],
    }
    if bad:
        path = _ocr_artifact_path(run_dir, f"{region_id}.switch.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        record["switch_json"] = str(path)
    return record


def edit_fields(run_dir: Path, evidence_id: str, patches) -> dict:
    """Rewrite only the named keys (value/raw/status/conflict_group) of one
    proposal, or — when the id is a per-cell xlsx record id
    ({sha8}-x-{sheet}-{address}) — apply the D-09 human_supplement patch to that
    cell, or a conflict_group-only patch grouping it with another record (D-16).
    Either way the target JSON is rewritten (prior tokens go stale), the ledger
    is untouched and extractor_original survives (edit is not an approve,
    MAP-06, D-15)."""
    run_dir = Path(run_dir)
    if not isinstance(patches, dict) or not patches:
        raise CulvertError(
            ["--patches must be a JSON object with keys: " + ", ".join(_PATCH_KEYS)]
        )
    cell = _find_cell(run_dir, str(evidence_id))
    if cell is not None:
        return _apply_cell_patch(run_dir, cell, patches)
    unknown = [k for k in patches if k not in _PATCH_KEYS]
    if unknown:
        raise CulvertError(
            [
                f"unknown patch keys: {', '.join(sorted(unknown))}; allowed: "
                + ", ".join(_PATCH_KEYS)
            ]
        )
    record = load_proposal(run_dir, evidence_id)
    for key in _PATCH_KEYS:
        if key in patches:
            record[key] = patches[key]
    if "conflict_group" in patches and not str(patches.get("conflict_group") or "").strip():
        raise CulvertError(["conflict_group must be a non-empty group id (D-16)"])
    if "raw" in patches and "value" not in patches:
        # the extractor's own mechanical normalisation, not a convention (D-13)
        record["value"] = _decimal_str(record.get("raw"))
    target = _proposal_path(run_dir, evidence_id)
    target.write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return record


# ---------------------------------------------------------------------------
# D-03/D-07 region proposals: the engineer marks a region on the RENDERED page,
# keeps, edits or drops it, and detail extract via region_id runs only after
# keep. Region artifacts live under run/culvert/regions beside the proposals.
# ---------------------------------------------------------------------------


def _region_json_path(run_dir: Path, region_id: str) -> Path:
    """regions/<region_id>.json, refusing traversal-shaped ids before any path
    is built and hash-guarding the run (T-09-06; pdfimg._valid_section_name)."""
    if not pdfimg._valid_section_name(str(region_id)):
        raise CulvertError(
            [
                f"invalid region id {region_id!r}: path separators and '.'/'..' "
                "are refused before any write under regions/ (T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "regions" / f"{region_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path


def _region_candidates(regions_dir: Path) -> list[str]:
    """Sorted candidate region ids in the regions directory (cluster view
    JSONs are excluded — they are not region records)."""
    if not regions_dir.is_dir():
        return []
    return sorted(
        p.stem for p in regions_dir.glob("*.json") if not p.name.endswith(".cluster.json")
    )


def load_region(run_dir: Path, region_id: str) -> dict:
    """One persisted region record, refusing an unknown id by naming candidates
    (load_proposal shape, T-09-06)."""
    run_dir = Path(run_dir)
    if not region_id:
        raise CulvertError(["--region-id is required for culvert region ops"])
    path = _region_json_path(run_dir, str(region_id))
    if not path.exists():
        raise CulvertError(
            [
                f"no culvert region {region_id}; regions: "
                + (
                    ", ".join(_region_candidates(path.parent))
                    or "none"
                )
            ]
        )
    return json.loads(path.read_text(encoding="utf-8"))


def propose_region(run_dir: Path, source, page: int, rect, region_id=None) -> dict:
    """Propose one culvert region (D-03): the caller rect is RENDER space —
    stored verbatim as rect_render and derotated as rect_unrotated (the space
    get_text/get_drawings report, RESEARCH Pattern 4). A rect covering the full
    mediabox is status pending with a D-03 basis: the whole page or title block
    is never a default quantity table. The preview PNG is drawn on a freshly
    opened WORK COPY (the source is never saved) and both artifacts land under
    run/culvert/regions through require_run_artifact (T-09-06). Re-calling with
    an existing region_id and a new rect is the D-03 edit path: rect/preview are
    overwritten and status returns to proposed (or pending for a whole-page
    rect). Nothing is approved here (D-11)."""
    run_dir = Path(run_dir)
    src = pdfimg.require_recorded_source(run_dir, Path(source))  # WR-02
    errors: list[str] = []
    r = pdfimg._rect(rect, errors, "region rect")
    if errors:
        raise PdfImgError(errors)
    if region_id in (None, ""):
        existing = _region_candidates(run_dir / "culvert" / "regions")
        region_id = f"p{page}-r{len(existing) + 1}"
    else:
        region_id = str(region_id)
    region_json = _region_json_path(run_dir, region_id)
    preview_png = region_json.with_name(f"{region_id}.png")
    pdfimg.require_run_artifact(run_dir, preview_png)
    sha = sha256_file(src)
    doc = pymupdf.open(src)
    try:
        if page < 0 or page >= doc.page_count:
            raise CulvertError(
                [f"page {page} out of range: {src} has {doc.page_count} page(s)"]
            )
        pg = doc[page]
        unrot = derotate_user_rect(pg, r)
        mediabox = (
            Decimal(str(pg.mediabox.x0)),
            Decimal(str(pg.mediabox.y0)),
            Decimal(str(pg.mediabox.x1)),
            Decimal(str(pg.mediabox.y1)),
        )
        rotation = int(pg.rotation)
        full_page = (
            unrot[0] <= mediabox[0]
            and unrot[1] <= mediabox[1]
            and unrot[2] >= mediabox[2]
            and unrot[3] >= mediabox[3]
        )
        # the overlay is drawn in the SAME space get_text/get_drawings report
        # (unrotated mediabox), so the derotated rect lands exactly on the
        # marked location of the rendered pixmap (RESEARCH Pattern 4)
        with pdfimg._work_page(src, page) as (_wd, wpg):
            shape = wpg.new_shape()
            shape.draw_rect(
                pymupdf.Rect(
                    float(unrot[0]), float(unrot[1]), float(unrot[2]), float(unrot[3])
                )
            )
            shape.finish(color=(1, 0, 0), width=1)
            shape.commit(overlay=True)
            pix = wpg.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
    finally:
        doc.close()
    status = "pending" if full_page else "proposed"
    record = {
        "region_id": region_id,
        "page": page,
        "source": str(src),
        "sha256": sha,
        "rect_render": [str(v) for v in r],
        "rect_unrotated": [str(v) for v in unrot],
        "rotation": rotation,
        "space": LOCATOR_SPACE,
        "status": status,
        "preview_png": str(preview_png),
    }
    if full_page:
        record["basis"] = "full-page region is not a default quantity table (D-03)"
    region_json.parent.mkdir(parents=True, exist_ok=True)
    preview_png.write_bytes(pix.tobytes("png"))
    region_json.write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return record


def decide_region(run_dir: Path, region_id: str, decision: str) -> dict:
    """Write one region decision (D-03): keep is granted only from proposed (a
    pending whole-page region must first be edited to a smaller rect and a
    dropped region is edited back through propose_region); drop is granted from
    proposed, pending or kept and deletes nothing — extractor_original
    proposals already stored survive. Unknown ids error naming candidates."""
    run_dir = Path(run_dir)
    action = str(decision or "").strip().casefold()
    if action not in ("keep", "drop"):
        raise CulvertError(
            [f"region decision must be keep or drop, not {decision!r} (D-03)"]
        )
    path = _region_json_path(run_dir, str(region_id))
    if not path.exists():
        raise CulvertError(
            [
                f"no culvert region {region_id}; regions: "
                + (", ".join(_region_candidates(path.parent)) or "none")
            ]
        )
    region = json.loads(path.read_text(encoding="utf-8"))
    status = str(region.get("status") or "proposed")
    if action == "keep":
        if status != "proposed":
            raise CulvertError(
                [
                    f"region {region_id} status is {status}; keep is granted only "
                    "from proposed (edit the region first, D-03)"
                ]
            )
        region["status"] = "kept"
    else:
        if status == "dropped":
            raise CulvertError([f"region {region_id} is already dropped (D-03)"])
        region["status"] = "dropped"
    path.write_text(
        json.dumps(region, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return region


# ---------------------------------------------------------------------------
# PDF-05/D-05/D-06 grid proposals: find_tables clipped to a KEPT region's
# unrotated rect proposes a row/col grid under run/culvert/grids. One grid per
# region (grid_id == region_id) so the MAP-05 extract-approve path keys the
# grid by the same evidence_id.
# ---------------------------------------------------------------------------


def _grid_json_path(run_dir: Path, grid_id: str) -> Path:
    """grids/<grid_id>.json, refusing traversal-shaped ids before any path is
    built (T-09-06; _region_json_path shape)."""
    if not pdfimg._valid_section_name(str(grid_id)):
        raise CulvertError(
            [
                f"invalid grid id {grid_id!r}: path separators and '.'/'..' "
                "are refused before any write under grids/ (T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "grids" / f"{grid_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path


def load_grid(run_dir: Path, grid_id: str) -> dict:
    """One persisted grid proposal, refusing an unknown id by naming
    candidates (load_region shape, T-09-06)."""
    run_dir = Path(run_dir)
    if not grid_id:
        raise CulvertError(["--grid-id is required for culvert grid ops"])
    path = _grid_json_path(run_dir, str(grid_id))
    if not path.exists():
        candidates = (
            sorted(p.stem for p in path.parent.glob("*.json"))
            if path.parent.is_dir()
            else []
        )
        raise CulvertError(
            [f"no culvert grid {grid_id}; grids: " + (", ".join(candidates) or "none")]
        )
    return json.loads(path.read_text(encoding="utf-8"))


_UNIT_TOKENS = (
    "mm",
    "cm",
    "m",
    "m2",
    "m3",
    "kg",
    "t",
    "ton",
    "%",
    "cai",
    "cái",
    "con",
    "bo",
    "bộ",
)


def _unit_like_row(values) -> bool:
    """One extract row whose every non-empty raw is a bare unit token — the
    proposal nominates it as the unit row (the engineer confirms, D-05)."""
    raws = [str(v or "").strip().casefold() for v in values if str(v or "").strip()]
    return bool(raws) and all(r in _UNIT_TOKENS for r in raws)


def _cell_text(raw) -> str:
    """An extract hole is an EMPTY cell: '' (None or blank never becomes a
    filled value, D-05)."""
    return str(raw) if raw is not None and str(raw).strip() else ""


def propose_grid(run_dir: Path, region_id: str) -> dict:
    """Propose one vector table grid from a KEPT region (PDF-05, D-05):
    find_tables(clip=region rect_unrotated, strategy='lines') + Table.extract()
    as a PROPOSAL only — never an official quantity table. pymupdf's detected
    header row is stored verbatim as title_row (raw or null per name) and an
    all-unit-like first extract row is nominated as unit_row, otherwise [].
    Every extract hole stays an empty cell (raw '', value None, status empty):
    no neighbour fill, no zero, no re-extract that invents values (D-05, D-06).
    No table, or a table bbox covering >=90 percent of the page mediabox (a
    page frame or title block), stays status pending with a basis and can never
    be extract-approved (PDF-05). Re-proposing the same region_id is the edit
    path: the JSON is overwritten. The source is never saved; nothing is
    approved here (D-11)."""
    run_dir = Path(run_dir)
    region = load_region(run_dir, str(region_id))
    status = str(region.get("status") or "proposed")
    if status != "kept":
        raise CulvertError(
            [
                f"region {region_id} status is {status}; grid propose requires a "
                "kept region (D-03 — grid extract is detail extract)"
            ]
        )
    src = pdfimg.require_recorded_source(run_dir, Path(str(region.get("source") or "")))
    page = int(region.get("page") or 0)
    clip = region.get("rect_unrotated")
    if not clip or len(clip) != 4:
        raise CulvertError([f"region {region_id} has no rect_unrotated"])
    sha = sha256_file(src)
    grid_id = str(region_id)
    doc = pymupdf.open(src)
    cells: list[dict] = []
    title_row: list = []
    unit_row: list = []
    basis = ""
    try:
        if page < 0 or page >= doc.page_count:
            raise CulvertError(
                [f"page {page} out of range: {src} has {doc.page_count} page(s)"]
            )
        pg = doc[page]
        clip_rect = pymupdf.Rect(
            float(clip[0]), float(clip[1]), float(clip[2]), float(clip[3])
        )
        # clip is mandatory (T-09-05, RESEARCH Pitfall 6): an unclipped CAD
        # sheet detects its page frame as a table
        tables = pg.find_tables(clip=clip_rect, strategy="lines").tables
        mediabox = [
            Decimal(str(v))
            for v in (pg.mediabox.x0, pg.mediabox.y0, pg.mediabox.x1, pg.mediabox.y1)
        ]
        rotation = int(pg.rotation)
        table = tables[0] if tables else None
        if table is None:
            basis = "no table detected in the kept region (PDF-05)"
        else:
            page_area = (mediabox[2] - mediabox[0]) * (mediabox[3] - mediabox[1])
            tx0, ty0, tx1, ty1 = (Decimal(str(v)) for v in table.bbox)
            table_area = (tx1 - tx0) * (ty1 - ty0)
            if page_area and table_area / page_area >= Decimal("0.9"):
                basis = (
                    "table bbox covers >=90 percent of the page mediabox: a page "
                    "frame or title block is not a quantity grid (PDF-05)"
                )
        if not basis:
            extract = table.extract() or []
            title_row = [
                str(n) if str(n or "").strip() else None
                for n in (table.header.names or [])
            ]
            if extract and _unit_like_row(extract[0]):
                unit_row = [_cell_text(v) or None for v in extract[0]]
            for r_idx, t_row in enumerate(table.rows):
                raws = extract[r_idx] if r_idx < len(extract) else []
                for c_idx, cell_rect in enumerate(t_row.cells):
                    rect = pymupdf.Rect(cell_rect)
                    bbox = [
                        str(Decimal(str(v)))
                        for v in (rect.x0, rect.y0, rect.x1, rect.y1)
                    ]
                    text = _cell_text(raws[c_idx] if c_idx < len(raws) else "")
                    comp = _component_for(text)
                    cells.append(
                        {
                            "id": f"c{len(cells)}",
                            "row": r_idx,
                            "col": c_idx,
                            "raw": text,
                            "value": _decimal_str(text),
                            "bbox": bbox,
                            "locator": {
                                "space": LOCATOR_SPACE,
                                "page": page,
                                "bbox": bbox,
                            },
                            "status": "ok" if text else "empty",
                            "component": None if comp == "unclassified" else comp,
                        }
                    )
    finally:
        doc.close()
    record = {
        "grid_id": grid_id,
        "region_id": grid_id,
        "source": str(src),
        "sha256": sha,
        "page": page,
        "space": LOCATOR_SPACE,
        "rotation": rotation,
        "title_row": title_row,
        "unit_row": unit_row,
        "cells": cells,
        "status": "pending" if basis else "proposed",
        "preview_png": region.get("preview_png"),
    }
    if basis:
        record["basis"] = basis
    path = _grid_json_path(run_dir, grid_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def _ocr_rows(words) -> list[list[dict]]:
    """Cluster OCR words into rows by overlapping y (unrotated space, RESEARCH
    "Don't Hand-Roll"): a word joins the current band when its y-range
    overlaps it, else a new row starts. Each row's words are sorted by x0."""
    rows: list[dict] = []
    for w in sorted(words, key=lambda w: (float(w["bbox"][1]), float(w["bbox"][0]))):
        y0, y1 = float(w["bbox"][1]), float(w["bbox"][3])
        if rows and y0 < rows[-1]["y1"] and y1 > rows[-1]["y0"]:
            band = rows[-1]
            band["y0"], band["y1"] = min(band["y0"], y0), max(band["y1"], y1)
            band["words"].append(w)
        else:
            rows.append({"y0": y0, "y1": y1, "words": [w]})
    return [
        sorted(band["words"], key=lambda w: float(w["bbox"][0])) for band in rows
    ]


def _ocr_col_bands(words) -> list[list[float]]:
    """Merge word x-intervals into sorted disjoint column bands (strict
    overlap — touching columns stay separate)."""
    bands: list[list[float]] = []
    for x0, x1 in sorted((float(w["bbox"][0]), float(w["bbox"][2])) for w in words):
        if bands and x0 < bands[-1][1]:
            bands[-1][1] = max(bands[-1][1], x1)
        else:
            bands.append([x0, x1])
    return bands


def _ocr_col_index(bands, x0: float, x1: float) -> int:
    """The column band holding a word's x-center; a center in a gap between
    bands takes the nearest band (never drops the word)."""
    center = (x0 + x1) / 2.0
    best, best_d = 0, None
    for i, (b0, b1) in enumerate(bands):
        d = 0.0 if b0 <= center <= b1 else min(abs(center - b0), abs(center - b1))
        if best_d is None or d < best_d:
            best, best_d = i, d
    return best


def _union_bbox(bboxes) -> list[str]:
    """Decimal-string union rect of word bboxes (the grouped cell region)."""
    xs0 = [float(b[0]) for b in bboxes]
    ys0 = [float(b[1]) for b in bboxes]
    xs1 = [float(b[2]) for b in bboxes]
    ys1 = [float(b[3]) for b in bboxes]
    return [
        str(Decimal(str(min(xs0)))),
        str(Decimal(str(min(ys0)))),
        str(Decimal(str(max(xs1)))),
        str(Decimal(str(max(ys1)))),
    ]


def propose_grid_ocr(run_dir: Path, region_id, tessdata_dir=None, dpi=None) -> dict:
    """Propose one OCR table grid from a KEPT region (PDF-07, D-05): the pass-1
    words of ocr_region_words are grouped into rows by overlapping y and
    columns by x-bands — find_tables is NEVER called on a raster clip. The
    record copies the Phase 09 vector grid shape and adds method "ocr" plus an
    extractor_original snapshot of ALL cells/title_row/unit_row taken before
    the grid is written, so a later edit or approval can never be rewritten
    into extractor success (D-05, D-08, T-10-04). propose_grid_ocr is a
    kept-region OCR producer under locked D-01/D-03/PDF-09 (same as
    propose_fields_ocr): pass 1 on rect_unrotated, exactly ONE
    light_process_copy + second ocr_region_words pass on the processed copy,
    then write_region_previews — the per-cell uncertainty reasons are REQUIRED
    from those two passes (never a numeric confidence, D-07). Every hole the
    grouping leaves stays raw '' / value null / status empty: no zero, no
    neighbour fill (D-05, T-10-05); a hole cell carries issue empty_cell. A
    grouped bbox covering >=90 percent of the page mediabox is a page frame or
    title block and stays status pending with a basis (PDF-05). The source is
    never saved and nothing is approved here (D-11)."""
    run_dir = Path(run_dir)
    if not region_id:
        raise CulvertError(["--region-id is required for culvert OCR grid propose"])
    region = load_region(run_dir, str(region_id))
    status = str(region.get("status") or "proposed")
    if status != "kept":
        raise CulvertError(
            [
                f"region {region_id} status is {status}; OCR grid propose requires "
                "a kept region (D-03 — grid extract is detail extract)"
            ]
        )
    src = pdfimg.require_recorded_source(run_dir, Path(str(region.get("source") or "")))
    page = int(region.get("page") or 0)
    rect = region.get("rect_unrotated")
    if not rect:
        raise CulvertError([f"region {region_id} has no rect_unrotated"])
    d = int(dpi) if dpi else ocrimg.DEFAULT_DPI
    ocrimg.require_ocr(tessdata_dir)  # a missing runtime is a named OcrError (PDF-08)
    sha = sha256_file(src)
    doc = pymupdf.open(src)
    try:
        pg = doc[page]
        words, chain = ocrimg.ocr_region_words(
            pg, rect, dpi=d, language=ocrimg.DEFAULT_LANGUAGE, tessdata_dir=tessdata_dir
        )
        # D-01/D-02: exactly ONE light pass — the second call reads the
        # processed copy; no loop, no third reading (the fields-OCR shape).
        words2, _chain2 = ocrimg.ocr_region_words(
            pg, rect, dpi=d, language=ocrimg.DEFAULT_LANGUAGE, tessdata_dir=tessdata_dir, light=True
        )
        # D-03: original clip beside the processed copy + ops sidecar under
        # run/culvert/ocr/ — the engineer sees what pass 2 changed
        ocrimg.write_region_previews(
            run_dir,
            str(region_id),
            *ocrimg.clip_light_pair(pg, rect, d),
            list(ocrimg.LIGHT_OPS),
            dpi=d,
        )
        mediabox = [
            Decimal(str(v))
            for v in (pg.mediabox.x0, pg.mediabox.y0, pg.mediabox.x1, pg.mediabox.y1)
        ]
        rotation = int(pg.rotation)
    finally:
        doc.close()
    rows = _ocr_rows(words)
    bands = _ocr_col_bands(words)
    basis = ""
    if not rows:
        basis = "no OCR words read in the kept region (PDF-05)"
    else:
        page_area = (mediabox[2] - mediabox[0]) * (mediabox[3] - mediabox[1])
        grouped = _union_bbox([w["bbox"] for w in words])
        gx0, gy0, gx1, gy1 = (Decimal(v) for v in grouped)
        if page_area and (gx1 - gx0) * (gy1 - gy0) / page_area >= Decimal("0.9"):
            basis = (
                "grouped bbox covers >=90 percent of the page mediabox: a page "
                "frame or title block is not a quantity grid (PDF-05)"
            )
    # pass-1 word order (row-major, x within row) indexes the pass-2
    # counterparts the same way propose_fields_ocr matches readings
    flat_rows = []
    for row in rows:
        slots: dict[int, list[dict]] = {}
        for w in row:
            idx = _ocr_col_index(bands, float(w["bbox"][0]), float(w["bbox"][2]))
            slots.setdefault(idx, []).append(w)
        flat_rows.append(slots)
    ncols = len(bands)
    title_row = []
    unit_row: list = []
    if flat_rows:
        title_row = [
            _cell_text(" ".join(str(w["text"]) for w in flat_rows[0].get(c, [])))
            or None
            for c in range(ncols)
        ]
        if _unit_like_row(
            [" ".join(str(w["text"]) for w in flat_rows[0].get(c, [])) for c in range(ncols)]
        ):
            unit_row = [
                _cell_text(" ".join(str(w["text"]) for w in flat_rows[0].get(c, [])))
                or None
                for c in range(ncols)
            ]
    cells: list[dict] = []
    texts_all = [str(w["text"]) for w in words] + [str(w["text"]) for w in words2]
    has_unit = _has_unit_token(texts_all)
    flat_index = 0  # pass-1 word position, matched against words2 (fields shape)
    for r_idx, slots in enumerate(flat_rows):
        row_y0 = min(float(w["bbox"][1]) for ws in slots.values() for w in ws)
        row_y1 = max(float(w["bbox"][3]) for ws in slots.values() for w in ws)
        n_words = sum(len(ws) for ws in slots.values())
        misaligned = bool(title_row) and n_words != len(title_row)
        for c_idx in range(ncols):
            group = slots.get(c_idx, [])
            raw = _cell_text(" ".join(str(w["text"]) for w in group))
            comp = _component_for(raw)
            if group:
                bbox = _union_bbox([w["bbox"] for w in group])
                uncertainty: list[str] = []
                text2 = " ".join(
                    str(words2[i - 1]["text"])
                    for i in range(flat_index + 1, flat_index + len(group) + 1)
                    if 0 < i <= len(words2)
                )
                if not words2:
                    uncertainty.append("source_unclear")
                elif text2 != raw:
                    uncertainty.append("pass1_pass2_differ")
                if chr(0xFFFD) in raw or chr(0xFFFD) in text2:
                    uncertainty.append("ocr_char_unclear")
                if _decimal_str(raw) is not None and not has_unit:
                    uncertainty.append("missing_unit")
                if misaligned:
                    uncertainty.append("column_alignment")
                flat_index += len(group)
                status_cell = "ok"
                issue = None
            else:
                # a hole the grouping left: the slot's own band geometry is the
                # locator — raw stays '', value None, no 0, no neighbour (D-05)
                bbox = [
                    str(Decimal(str(bands[c_idx][0]))),
                    str(Decimal(str(row_y0))),
                    str(Decimal(str(bands[c_idx][1]))),
                    str(Decimal(str(row_y1))),
                ]
                uncertainty = []
                status_cell = "empty"
                issue = "empty_cell"
            cells.append(
                {
                    "id": f"c{len(cells)}",
                    "row": r_idx,
                    "col": c_idx,
                    "raw": raw,
                    "value": _decimal_str(raw),
                    "bbox": bbox,
                    "locator": {"space": LOCATOR_SPACE, "page": page, "bbox": bbox},
                    "status": status_cell,
                    "component": None if comp == "unclassified" else comp,
                    "uncertainty": uncertainty,
                    **({"issue": issue} if issue else {}),
                }
            )
    record = {
        "grid_id": str(region_id),
        "region_id": str(region_id),
        "source": str(src),
        "sha256": sha,
        "page": page,
        "space": LOCATOR_SPACE,
        "rotation": rotation,
        "method": "ocr",
        "title_row": title_row,
        "unit_row": unit_row,
        "cells": cells,
        "status": "pending" if basis else "proposed",
        "preview_png": region.get("preview_png"),
        "ocr": chain,
        # T-10-04: the snapshot is taken from the pass-1 cells BEFORE the grid
        # is written; edit_grid never rewrites it (D-08, MAP-06)
        "extractor_original": {
            "cells": deepcopy(cells),
            "title_row": deepcopy(title_row),
            "unit_row": deepcopy(unit_row),
        },
    }
    if basis:
        record["basis"] = basis
    path = _grid_json_path(run_dir, str(region_id))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


_EDIT_OPS = ("split", "merge", "reassign")


def _cell_id(cell) -> int:
    try:
        return int(str(cell.get("id") or "")[1:])
    except ValueError:
        return -1


def _require_cell_ids(cells, ids) -> None:
    """Unknown cell ids error naming the candidates and never guess (D-06,
    D-15 analog)."""
    known = [str(c.get("id")) for c in cells]
    unknown = [i for i in ids if i not in known]
    if unknown:
        raise CulvertError(
            [
                f"unknown cell id(s): {', '.join(unknown)}; cell ids: "
                + ", ".join(known)
                + " (D-06)"
            ]
        )


def _require_index(cells, axis: str, target: int) -> None:
    """One existing row/col index, else an error naming the candidates."""
    existing = sorted({int(c[axis]) for c in cells})
    if target not in existing:
        raise CulvertError(
            [
                f"unknown {axis} {target}; existing {axis}s: "
                + ", ".join(str(v) for v in existing)
                + " (D-06)"
            ]
        )


def _int_targets(edit: dict, key: str) -> list[int]:
    try:
        return [int(v) for v in (edit.get(key) or [])]
    except (TypeError, ValueError):
        raise CulvertError([f"{key} must be integers (D-06)"])


def _insert_empty(cells: list[dict], axis: str, index: int) -> list[dict]:
    """split: insert one EMPTY duplicate after the named row/col — the copy
    inherits the detected cell region as its locator but keeps raw '', value
    None, status empty: no value is ever invented (D-06)."""
    other = "col" if axis == "row" else "row"
    out: list[dict] = []
    next_id = max((_cell_id(c) for c in cells), default=-1) + 1
    for c in cells:
        idx = int(c[axis])
        out.append({**c, axis: idx + 1} if idx > index else c)
        if idx == index:
            out.append(
                {
                    **c,
                    "id": f"c{next_id}",
                    "raw": "",
                    "value": None,
                    "status": "empty",
                    "component": None,
                }
            )
            next_id += 1
    out.sort(key=lambda c: (int(c[axis]), int(c[other])))
    return out


def _merge_pair(cells: list[dict], axis: str, a: int, b: int) -> list[dict]:
    """Collapse two adjacent rows/cols: every surviving cell keeps its OWN raw
    string and locator; a position holding text in BOTH merged rows/cols is
    refused (never guessed), an empty survivor stays empty (D-06)."""
    other = "col" if axis == "row" else "row"
    firsts = {int(c[other]): c for c in cells if int(c[axis]) == a}
    seconds = {int(c[other]): c for c in cells if int(c[axis]) == b}
    merged: list[dict] = []
    for k in sorted(set(firsts) | set(seconds)):
        ca, cb = firsts.get(k), seconds.get(k)
        pair = [c for c in (ca, cb) if c is not None]
        non_empty = [c for c in pair if str(c.get("raw") or "").strip()]
        if len(non_empty) == 2:
            raise CulvertError(
                [
                    f"merge would discard cell values: {axis} {a} {other} {k} "
                    f"({ca['raw']!r}) and {axis} {b} {other} {k} ({cb['raw']!r}) "
                    "both hold text; reassign first (D-06)"
                ]
            )
        keep = dict(non_empty[0] if non_empty else pair[0])
        keep[axis] = a
        merged.append(keep)
    out = merged + [{**c, axis: int(c[axis]) - 1} for c in cells if int(c[axis]) not in (a, b)]
    out.sort(key=lambda c: (int(c[axis]), int(c[other])))
    return out


def edit_grid(run_dir: Path, grid_id: str, edits) -> dict:
    """Apply D-06 structure edits to ONE stored grid: reassign sets/clears the
    component of named cell ids; split inserts an EMPTY row/col after the named
    index (inheriting the detected cell region as its locator, never a value);
    merge collapses two adjacent rows/cols keeping every surviving cell's raw
    string and locator. Unknown ids error naming the candidates, a pending grid
    is refused (its only fix is a smaller region re-proposal), no cell is ever
    filled from a neighbour, and the source PDF is never touched (D-06,
    T-09-02). The grid JSON is rewritten — a new hash stale-dates any prior
    extract token (MAP-06) — and NO ledger row is appended: edit is not an
    approve."""
    run_dir = Path(run_dir)
    if not isinstance(edits, list) or not edits:
        raise CulvertError(
            [
                "--edits must be a non-empty JSON list of "
                "{op: split|merge|reassign, rows?/cols?/cells?/component?} (D-06)"
            ]
        )
    grid = load_grid(run_dir, str(grid_id))
    if str(grid.get("status") or "") == "pending":
        raise CulvertError(
            [
                f"grid {grid_id} status is pending: edit the region rect and "
                "re-propose instead — edits never clear a pending structure (PDF-05)"
            ]
        )
    for edit in edits:
        if not isinstance(edit, dict) or str(edit.get("op") or "") not in _EDIT_OPS:
            raise CulvertError(
                [f"each edit needs op one of {', '.join(_EDIT_OPS)} (D-06)"]
            )
        op = str(edit["op"])
        if op == "reassign":
            component = edit.get("component")
            if component is not None and component not in SCOPE_COMPONENTS:
                raise CulvertError(
                    [
                        f"unknown component {component!r}; components: "
                        + ", ".join(SCOPE_COMPONENTS)
                    ]
                )
            ids = [str(i) for i in (edit.get("cells") or [])]
            if not ids:
                raise CulvertError(["reassign names cell ids (D-06)"])
            _require_cell_ids(grid.get("cells") or [], ids)
            wanted = set(ids)
            grid["cells"] = [
                {**c, "component": component} if str(c.get("id")) in wanted else c
                for c in (grid.get("cells") or [])
            ]
            continue
        if (edit.get("rows") is None) == (edit.get("cols") is None):
            raise CulvertError([f"{op} names exactly one of rows or cols (D-06)"])
        axis = "row" if edit.get("rows") is not None else "col"
        cells = [dict(c) for c in (grid.get("cells") or [])]
        if op == "split":
            targets = _int_targets(edit, "rows" if axis == "row" else "cols")
            for t in targets:
                _require_index(cells, axis, t)
            for t in sorted(targets, reverse=True):  # stable shifts
                cells = _insert_empty(cells, axis, t)
        else:  # merge
            targets = _int_targets(edit, "rows" if axis == "row" else "cols")
            if len(targets) != 2:
                raise CulvertError([f"merge names exactly two adjacent {axis}s (D-06)"])
            a, b = sorted(targets)
            for t in (a, b):
                _require_index(cells, axis, t)
            if b != a + 1:
                raise CulvertError(
                    [f"merge {axis}s {a} and {b} are not adjacent (D-06)"]
                )
            cells = _merge_pair(cells, axis, a, b)
        grid["cells"] = cells
    path = _grid_json_path(run_dir, str(grid_id))
    path.write_text(json.dumps(grid, ensure_ascii=False, indent=2), encoding="utf-8")
    return grid


def _culvert_token(
    evidence_id: str,
    payload: dict,
    gate: str,
    reviewer: str,
    driver: str,
    approved: bool = True,
    reason: str | None = None,
    field_ids=None,
    human_evidence: dict | None = None,
) -> dict:
    """The row shape classify_decisions reads as current: D-14 provenance
    splatted at ROW level exactly like pdfimg._pdf_token, with evidence_id
    instead of section (MAP-05). field_ids (D-14) records exactly the field
    list the approve named — it rides the row, never the hashed payload.
    human_evidence (D-05) is the host round-trip the MCP approve observed; the
    default stays the honest agent_param block and the core still refuses an
    unbacked human_confirmed=true."""
    row = {
        "evidence_id": evidence_id,
        "summary_hash": summary_hash(payload),
        "approved": approved,
        "gate": gate,
        "reviewer": reviewer,
    }
    if field_ids is not None:
        row["field_ids"] = [str(f) for f in field_ids]
    if reason:
        row["reason"] = reason
    row.update(
        official_provenance(
            gate,
            f"{gate}_approve" if approved else f"{gate}_reject",
            (
                f"{gate} approval for evidence {evidence_id}"
                if approved
                else f"{gate} refusal for evidence {evidence_id}: {reason}"
            ),
            payload,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return row


# ---------------------------------------------------------------------------
# PDF-02 page inventory: classify each page from word/drawing/image counts
# plus image metadata. An image table is NEVER reported as read because the
# page also carries vector text (T-09-05, PDF-02).
# ---------------------------------------------------------------------------


def _boq_raster(image) -> bool:
    """A BOQ-table raster: an embedded image with both pixel dimensions >= 256
    and a 1-bit, DeviceGray or gray-ICC colourspace. `image` is a
    get_images(full=True) tuple (xref, smask, width, height, bpc, colorspace,
    ...) or a dict with width/height/colorspace and optional bpc. pymupdf
    stores gray pixmaps as ICCBased(Gray, ...), so a gray-ICC name counts as
    DeviceGray; an RGB ICC name never does."""
    if isinstance(image, dict):
        width, height = image.get("width"), image.get("height")
        bpc, colorspace = image.get("bpc"), image.get("colorspace")
    else:
        width, height = image[2], image[3]
        bpc, colorspace = image[4], image[5]
    try:
        big = int(width) >= 256 and int(height) >= 256
    except (TypeError, ValueError):
        return False
    gray = bpc == 1 or colorspace in (1, "DeviceGray") or "gray" in str(colorspace).casefold()
    return big and gray


def classify_page(word_count: int, image_count: int, drawing_count: int, images=()):
    """PDF-02 classification of one page. words==0 and images==0 and
    drawings==0 -> empty; words==0 and images>0 -> image_or_scan; words==0 and
    drawings>0 -> vector_path; words>0 plus a BOQ raster -> image_table;
    words>0 and images>0 (no BOQ raster) -> mixed; else vector_text. Every
    image-bearing class is ocr_needed and never a successful table read."""
    boq = [im for im in (images or ()) if _boq_raster(im)]
    if word_count == 0 and image_count == 0 and drawing_count == 0:
        cls, ocr = "empty", False
    elif word_count == 0 and image_count > 0:
        cls, ocr = "image_or_scan", True
    elif word_count == 0 and drawing_count > 0:
        cls, ocr = "vector_path", False
    elif word_count > 0 and boq:
        cls, ocr = "image_table", True
    elif word_count > 0 and image_count > 0:
        cls, ocr = "mixed", True
    else:
        cls, ocr = "vector_text", False
    return {"class": cls, "ocr_needed": ocr, "boq_rasters": boq}


def _image_meta(image) -> dict:
    """Traceable metadata for one embedded image (get_images(full=True) tuple
    or dict) — dimensions, bit depth and colourspace only, never pixels. The
    placement from get_image_info (page-space bbox + transform, PDF-07) is
    copied through as Decimal strings when present so an OCR locator can chain
    back to the embedded image; the table is still never reported as read."""
    if isinstance(image, dict):
        width, height = image.get("width"), image.get("height")
        bpc, colorspace = image.get("bpc"), image.get("colorspace")
    else:
        width, height, bpc, colorspace = image[2], image[3], image[4], image[5]
    meta = {
        "width": width,
        "height": height,
        "bpc": bpc,
        "colorspace": str(colorspace) if colorspace is not None else None,
    }
    placement = (
        {k: image.get(k) for k in ("bbox", "transform")} if isinstance(image, dict) else {}
    )
    for key, values in placement.items():
        if values:
            meta[key] = [str(Decimal(str(v))) for v in values]
    return meta


def _page_images(page) -> list[dict]:
    """get_images(full=True) entries enriched with get_image_info(xrefs=True)
    metadata so the colourspace name distinguishes gray ICC (a BOQ raster) from
    RGB ICC — the live file reports numeric colorspace 1 for its gray tables
    (PDF-02, RESEARCH probe); the placement bbox/transform ride along for the
    locator chain (PDF-07). Falls back to the plain tuple on any
    get_image_info failure."""
    images = list(page.get_images(full=True))
    try:
        infos = {i.get("xref"): i for i in page.get_image_info(xrefs=True)}
    except (RuntimeError, ValueError, TypeError):
        infos = {}
    enriched: list[dict] = []
    for im in images:
        info = infos.get(im[0]) or {}
        entry = {
            "xref": im[0],
            "width": info.get("width", im[2]),
            "height": info.get("height", im[3]),
            "bpc": info.get("bpc", im[4]),
            "colorspace": info.get("cs-name") or im[5],
        }
        if info.get("bbox"):
            entry["bbox"] = list(info["bbox"])
        if info.get("transform"):
            entry["transform"] = list(info["transform"])
        enriched.append(entry)
    return enriched


def _identity_labels(page, index: int) -> list[dict]:
    """Raw get_text("words") tokens with unrotated bboxes — Vietnamese is kept
    verbatim, never "fixed" (D-01); labels are evidence strings, not scope."""
    return [
        {
            "text": str(w[4]),
            "bbox": [
                str(Decimal(str(w[0]))),
                str(Decimal(str(w[1]))),
                str(Decimal(str(w[2]))),
                str(Decimal(str(w[3]))),
            ],
            "page": index,
        }
        for w in page.get_text("words")
    ]


def inventory_pages(run_dir: Path, source) -> dict:
    """Per-page classification into run/culvert/pages.json (PDF-02): rotation,
    page.rect/mediabox/cropbox, word/drawing/image counts, class, ocr_needed,
    raw identity labels, and one region record per BOQ raster. get_drawings is
    used only as a count — no path payloads are persisted. The source is never
    saved and no page ever reports a read image table."""
    run_dir = Path(run_dir)
    src = pdfimg.require_recorded_source(run_dir, Path(source))
    sha = sha256_file(src)
    doc = pymupdf.open(src)
    pages: list[dict] = []
    try:
        for n, page in enumerate(doc):
            words = page.get_text("words")
            images = _page_images(page)
            drawing_count = len(page.get_drawings())
            verdict = classify_page(len(words), len(images), drawing_count, images)
            record = {
                "page": n,
                "width": str(Decimal(str(page.rect.width))),
                "height": str(Decimal(str(page.rect.height))),
                "rotation": int(page.rotation),
                "mediabox": [
                    str(Decimal(str(v)))
                    for v in (page.mediabox.x0, page.mediabox.y0, page.mediabox.x1, page.mediabox.y1)
                ],
                "cropbox": [
                    str(Decimal(str(v)))
                    for v in (page.cropbox.x0, page.cropbox.y0, page.cropbox.x1, page.cropbox.y1)
                ],
                "word_count": len(words),
                "drawing_count": drawing_count,
                "image_count": len(images),
                "class": verdict["class"],
                "ocr_needed": verdict["ocr_needed"],
                "identity_labels": _identity_labels(page, n),
                "text_encoding": "raw_unconfirmed",
            }
            if record["class"] == "vector_text" and drawing_count > 0:
                record["vector_path_count"] = drawing_count
            if images:
                # an embedded image is never a read table: the flag stays False
                # and image_table/mixed/image_or_scan pages stay ocr_needed.
                record["image_table_read"] = False
            for i, image in enumerate(verdict["boq_rasters"]):
                record.setdefault("regions", []).append(
                    {
                        "class": "image_table",
                        "ocr_needed": True,
                        "image_table_read": False,
                        "image_index": i,
                        **_image_meta(image),
                    }
                )
            pages.append(record)
    finally:
        doc.close()
    target = run_dir / "culvert" / "pages.json"
    pdfimg.require_run_artifact(run_dir, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {"source": str(src), "sha256": sha, "pages": pages},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return {"source": str(src), "sha256": sha, "pages": pages}


def _component_for(text: str) -> str:
    """Proposal-only component bucket by raw label keywords (D-02); anything
    unlabelled stays unclassified."""
    folded = (text or "").casefold()
    for comp, keywords in _COMPONENT_KEYWORDS.items():
        if any(k.casefold() in folded for k in keywords):
            return comp
    return "unclassified"


def _foreign_token(text: str) -> bool:
    folded = (text or "").casefold()
    return any(marker in folded for marker in _FOREIGN_MARKERS)


def propose_scope(run_dir: Path) -> dict:
    """Propose the culvert scope (PDF-03, D-01, D-02): PDF page items from
    pages.json plus one item per recorded xlsx/xlsm sheet, bucketed into
    components by label keywords as a PROPOSAL only. Foreign/leftover identity
    (DG122 marks, 2x2x2 sheet leftovers) is copied into suspect[] with locators
    instead of being dropped. Nothing is confirmed here: confirmed starts False
    and filename/page-count/sheet-count never pre-fill include_ids (D-01).
    Grouping does not add numbers — there is no totals field (D-02)."""
    run_dir = Path(run_dir)
    pages_path = run_dir / "culvert" / "pages.json"
    if not pages_path.exists():
        raise CulvertError(
            ["no culvert/pages.json; run the page inventory first (kcs culvert --inventory)"]
        )
    pdfimg.require_run_artifact(run_dir, pages_path)
    inventory = json.loads(pages_path.read_text(encoding="utf-8"))
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    scope: dict = {"confirmed": False}
    for comp in SCOPE_COMPONENTS:
        scope[comp] = {"confirmed": False, "items": [], "include_ids": [], "exclude_ids": []}
    suspect: list[dict] = []

    src = inventory.get("source")
    sha = inventory.get("sha256")
    for rec in inventory.get("pages") or []:
        page_no = rec.get("page")
        labels = rec.get("identity_labels") or []
        page_text = " ".join(str(l.get("text") or "") for l in labels)
        item = {
            "id": f"{str(sha)[:8]}-p{page_no}",
            "source": src,
            "sha256": sha,
            "page": page_no,
            "class": rec.get("class"),
            "ocr_needed": rec.get("ocr_needed"),
            "label": page_text[:120],
            "locator": {"page": page_no, "space": LOCATOR_SPACE},
            "basis": f"pdf page {page_no} label {page_text[:120]!r}",
        }
        scope[_component_for(page_text)]["items"].append(item)
        for label in labels:
            text = str(label.get("text") or "")
            if _foreign_token(text):
                suspect.append(
                    {
                        "source": src,
                        "sha256": sha,
                        "page": page_no,
                        "bbox": label.get("bbox"),
                        "text": text,
                        "basis": f"page {page_no} bbox {label.get('bbox')}",
                        "reason": "identity token carries a foreign/leftover marker (DG122/2x2x2)",
                    }
                )

    for rec in manifest.get("sources") or []:
        path = Path(str(rec.get("path") or ""))
        if path.suffix.lower() not in (".xlsx", ".xlsm"):
            continue
        workbook_src = pdfimg.require_recorded_source(run_dir, path)
        recorded_sha = str(rec.get("sha256") or "")
        try:
            import openpyxl

            wb = openpyxl.load_workbook(
                workbook_src, read_only=True, data_only=True, keep_vba=True
            )
        except Exception as e:  # a recorded workbook that cannot be opened
            raise CulvertError([f"cannot open recorded workbook {workbook_src}: {e}"])
        try:
            for index, name in enumerate(wb.sheetnames):
                ws = wb[name]
                label_text, label_cell, hits = "", None, []
                for row in ws.iter_rows(min_row=1, max_row=10):
                    for cell in row:
                        value = cell.value
                        if value is None:
                            continue
                        text = str(value)
                        if not label_text:
                            label_text, label_cell = text, cell.coordinate
                        if _foreign_token(text):
                            hits.append((cell.coordinate, text))
                item = {
                    "id": f"{recorded_sha[:8]}-s{index}",
                    "source": str(workbook_src),
                    "sha256": recorded_sha,
                    "sheet": name,
                    "label": label_text[:120],
                    "locator": {"sheet": name, "cell": label_cell},
                    "basis": f"sheet {name} cell {label_cell}",
                }
                scope[_component_for(label_text)]["items"].append(item)
                for coordinate, text in hits:
                    suspect.append(
                        {
                            "source": str(workbook_src),
                            "sha256": recorded_sha,
                            "sheet": name,
                            "cell": coordinate,
                            "text": text,
                            "basis": f"sheet {name} cell {coordinate}",
                            "reason": "sheet header carries a leftover identity (DG122/2x2x2)",
                        }
                    )
        finally:
            wb.close()

    scope["suspect"] = suspect
    scope["excluded"] = []
    target = run_dir / "culvert" / "scope.json"
    pdfimg.require_run_artifact(run_dir, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(scope, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return scope


def scope_component(run_dir: Path, component: str) -> dict:
    """One component slice of scope.json, refusing unknown components."""
    run_dir = Path(run_dir)
    path = run_dir / "culvert" / "scope.json"
    if not path.exists():
        raise CulvertError(
            ["no culvert/scope.json; run the scope proposal first (kcs culvert --propose-scope)"]
        )
    if component not in SCOPE_COMPONENTS:
        raise CulvertError(
            [
                f"unknown component {component!r}; components: " + ", ".join(SCOPE_COMPONENTS)
            ]
        )
    pdfimg.require_run_artifact(run_dir, path)
    scope = json.loads(path.read_text(encoding="utf-8"))
    block = scope.get(component)
    if not isinstance(block, dict) or "confirmed" not in block:
        raise CulvertError([f"scope.json has no {component} component slice"])
    return block


def approve_scope_component(
    run_dir: Path,
    component: str,
    include_ids,
    exclude_ids,
    reviewer: str,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """Confirm ONE component (D-04): rewrite only that component's
    confirmed/include_ids/exclude_ids, leave every other component untouched,
    and append a culvert_scope token hashed on that component slice. The run
    itself is never marked complete by one component approve."""
    block = scope_component(run_dir, component)
    known = {str(item.get("id")) for item in block.get("items") or []}
    for key, ids in (("include_ids", include_ids), ("exclude_ids", exclude_ids)):
        unknown = [str(i) for i in ids if str(i) not in known]
        if unknown:
            raise CulvertError(
                [
                    f"unknown {component} item id(s): {', '.join(unknown)}; proposed ids: "
                    + (", ".join(sorted(known)) or "none")
                    + " (D-14 explicit id list)"
                ]
            )
    block["confirmed"] = True
    block["include_ids"] = [str(i) for i in include_ids]
    block["exclude_ids"] = [str(i) for i in exclude_ids]
    scope_path = run_dir / "culvert" / "scope.json"
    pdfimg.require_run_artifact(run_dir, scope_path)
    scope = json.loads(scope_path.read_text(encoding="utf-8"))
    scope[component] = block
    scope["confirmed"] = all(
        isinstance(scope.get(c), dict) and scope[c].get("confirmed") is True
        for c in SCOPE_COMPONENTS
    )
    scope_path.write_text(
        json.dumps(scope, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return _scope_token(component, block, reviewer, driver, human_evidence=human_evidence)


def _scope_token(
    component: str,
    block: dict,
    reviewer: str,
    driver: str,
    human_evidence: dict | None = None,
) -> dict:
    """The culvert_scope row shape audit._decision_key reads as
    culvert:scope:{component}: the hash covers that component's slice of
    scope.json only, so approving another component never stale-dates this
    token (D-04)."""
    row = {
        "component": component,
        "summary_hash": summary_hash(block),
        "approved": True,
        "gate": "culvert_scope",
        "reviewer": reviewer,
    }
    row.update(
        official_provenance(
            "culvert_scope",
            "culvert_scope_approve",
            f"culvert scope component {component} approved",
            block,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return row


# ---------------------------------------------------------------------------
# ING-08 per-cell XLSX evidence (D-08, D-09, D-10): openpyxl dual-open reads
# the cached value and the formula text of every used cell, the Tokenizer
# lists the direct RANGE operands, and every problem stays a PER-CELL issue —
# no fail-all, no neighbour fill, no zero, no recalculation, no Excel COM.
# ---------------------------------------------------------------------------

_SHEET_QUALIFIED = re.compile(r"^(?:'((?:[^']|'')+)'|([^!\[\]]+))!(.+)$")
_SUPPLEMENT_KEYS = (
    "value",
    "origin",
    "cache_missing_original",
    "source_locator",
    "source_sha256",
    "evidence_id",
)


def _operand_sheet(token: str) -> str | None:
    """The sheet prefix of a RANGE token ('Data'!A1, Data!A1, 'My Sheet'!A1:A2),
    else None for an unqualified operand ($W$4:$W$17, A1:A2). A workbook-level
    external reference ([1]Sheet!A1) carries the [n] index into the sheet name
    so the caller can refuse it."""
    match = _SHEET_QUALIFIED.match(token)
    if not match:
        return None
    quoted, plain = match.group(1), match.group(2)
    sheet = quoted.replace("''", "'") if quoted is not None else plain
    return sheet.strip() if sheet is not None else None


def _unquote_operand(token: str) -> str:
    """'Data'!A1 -> Data!A1: the sheet name is stored unquoted so the operand
    list reads like the formula the engineer sees; $ markers and the spill
    range stay verbatim (RESEARCH Pitfall 5)."""
    match = _SHEET_QUALIFIED.match(token)
    if match and match.group(1) is not None:
        return f"{match.group(1).replace(chr(39) + chr(39), chr(39))}!{match.group(3)}"
    return token


def cell_record(ws_cached, ws_formula, coord: str, sheet: str) -> dict:
    """One per-cell evidence record (ING-08, D-09, D-10): the raw literal, the
    Decimal-normalised value, the formula text and the cached value stay
    distinguished. Direct operands are the Tokenizer RANGE tokens (sheet-
    qualified refs verbatim). A formula without a usable numeric cache stays
    the per-cell issue no_numeric_cache while neighbouring cells keep reading
    (no fail-all, D-09); a RANGE whose sheet does not resolve inside the
    workbook is external_ref_unverified (never opened, D-10); an ArrayFormula
    records formula from .text and spill_ref from .ref; a Tokenizer failure is
    formula_unclear. Nothing is recalculated here (D-10)."""
    fcell = ws_formula[coord]
    record = {
        "sheet": sheet,
        "address": coord,
        "locator": {"sheet": sheet, "address": coord},
        "raw": None,
        "value": None,
        "formula": None,
        "cached": None,
        "operands": [],
        "issue": None,
    }
    fval = fcell.value
    cached = ws_cached[coord].value
    if hasattr(fval, "text"):
        # openpyxl.worksheet.formula.ArrayFormula: formula from .text, the
        # spill range from .ref (RESEARCH Pitfall 4)
        formula_text = str(fval.text)
    elif fcell.data_type != "f":
        raw = str(fval)
        record["raw"] = raw
        record["value"] = _decimal_str(raw)
        return record
    else:
        formula_text = str(fval)
    record["formula"] = formula_text
    if cached is not None:
        record["cached"] = str(cached)
        record["value"] = _decimal_str(cached)
    if hasattr(fval, "ref"):
        record["spill_ref"] = str(fval.ref)
    try:
        tokens = Tokenizer(formula_text)
        record["operands"] = [
            _unquote_operand(t.value) for t in tokens.items if t.subtype == "RANGE"
        ]
    except Exception:
        record["issue"] = "formula_unclear"
        return record
    sheet_names = {str(s).casefold() for s in ws_cached.parent.sheetnames}
    for token in record["operands"]:
        if token.startswith("["):
            # a workbook-level external reference is never opened or updated
            # (D-10, T-09-08)
            record["issue"] = "external_ref_unverified"
            record["missing_sheet"] = token
            return record
        ref = _operand_sheet(token)
        if ref and ref.casefold() not in sheet_names:
            # a sheet-qualified RANGE whose sheet is not in the workbook is
            # never opened and never updated (D-10, T-09-08)
            record["issue"] = "external_ref_unverified"
            record["missing_sheet"] = ref
            return record
    if record["value"] is None:
        # no usable numeric cache (missing OR cached text/empty, Pitfall 3):
        # the issue stays and the human supplies the number later (D-09)
        record["issue"] = "no_numeric_cache"
    elif hasattr(fval, "ref"):
        # a cached array formula still needs its spill reviewed (D-10)
        record["issue"] = "array_formula"
    return record


def _xlsx_json_path(run_dir: Path, sha: str, sheet: str) -> Path:
    """run/culvert/xlsx/{sha256[:8]}-{sheet}.json, refusing a traversal-shaped
    sheet name before any path is built (T-09-06; _region_json_path shape)."""
    name = f"{sha[:8]}-{sheet}"
    if not pdfimg._valid_section_name(name):
        raise CulvertError(
            [f"invalid sheet name {sheet!r} for an xlsx artifact path (T-09-06)"]
        )
    path = Path(run_dir) / "culvert" / "xlsx" / f"{name}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path


def _prior_cells(run_dir: Path, sha: str, sheet: str) -> dict:
    """Existing cell records of this same artifact keyed by address — the
    human_supplement facts a re-read of the unchanged source must carry
    forward (D-09)."""
    path = Path(run_dir) / "culvert" / "xlsx" / f"{sha[:8]}-{sheet}.json"
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(c.get("address")): dict(c) for c in payload.get("cells") or []}


def read_xlsx_evidence(run_dir: Path, source, sheet=None) -> dict:
    """Read one recorded XLSX source as per-cell evidence (ING-08, D-08):
    dual-open data_only=True (cached numbers) and data_only=False (formula
    text) with keep_vba, NEVER saving, never updating external links and never
    calling Excel COM. Every used cell of the named sheet (or every sheet when
    sheet is None) becomes a cell_record; a formula whose cache is missing
    stays the per-cell issue no_numeric_cache and the neighbouring numeric
    cells keep reading — the tabular fail-all contract is NOT copied here.
    Artifacts land at run/culvert/xlsx/{sha256[:8]}-{sheet}.json through
    require_run_artifact after require_recorded_source; a recorded
    human_supplement on the same cell survives the re-read (D-09)."""
    run_dir = Path(run_dir)
    src = pdfimg.require_recorded_source(run_dir, Path(source))  # WR-02, T-09-02
    sha = sha256_file(src)
    wb_cached = openpyxl.load_workbook(src, data_only=True, keep_vba=True)
    wb_formula = openpyxl.load_workbook(src, data_only=False, keep_vba=True)
    cells: list[dict] = []
    sheets: list[str] = []
    artifacts: list[str] = []
    try:
        names = [str(s) for s in wb_cached.sheetnames]
        if sheet is not None and str(sheet) not in names:
            raise CulvertError(
                [f"missing sheet {sheet}; sheets: " + ", ".join(names)]
            )
        sheets = [str(sheet)] if sheet is not None else names
        for name in sheets:
            path = _xlsx_json_path(run_dir, sha, name)
            prior = _prior_cells(run_dir, sha, name)
            ws_cached = wb_cached[name]
            ws_formula = wb_formula[name]
            records: list[dict] = []
            for row in ws_formula.iter_rows():
                for c in row:
                    if c.value is None or (
                        isinstance(c.value, str) and not c.value.strip()
                    ):
                        continue
                    record = cell_record(ws_cached, ws_formula, c.coordinate, name)
                    old = prior.get(record["address"])
                    if old and old.get("conflict_group"):
                        # an engineer-written conflict grouping is a run fact
                        # over the unchanged source, not session state (D-16)
                        record["conflict_group"] = old["conflict_group"]
                    if old and old.get("origin") == "human_supplement":
                        # the supplement is a run fact over the unchanged
                        # source, not session state (D-09)
                        for key in _SUPPLEMENT_KEYS:
                            if key in old:
                                record[key] = old[key]
                        record["issue"] = None
                    record["id"] = f"{sha[:8]}-x-{name}-{record['address']}"
                    records.append(record)
            payload = {
                "source": str(src),
                "sha256": sha,
                "sheet": name,
                "excerpt": "per-cell data excerpt (not an Excel screenshot; D-08)",
                "cells": records,
            }
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            artifacts.append(str(path))
            cells.extend(records)
    finally:
        wb_cached.close()
        wb_formula.close()
    return {
        "source": str(src),
        "sha256": sha,
        "sheets": sheets,
        "cells": cells,
        "artifacts": artifacts,
    }


_CELL_ADDRESS = re.compile(r"^([A-Z]+)(\d+)$")
_ROLE_KEYWORDS = (
    ("bvtc", ("bvtc",)),
    ("takeoff", ("bóc tách", "boc tach", "takeoff")),
    ("order", ("đặt hàng", "dat hang", "order")),
)


def _role_for_header(header: str) -> str:
    """bvtc / takeoff / order from casefolded header text, else unclear
    (D-11)."""
    folded = (header or "").casefold()
    for role, keywords in _ROLE_KEYWORDS:
        if any(keyword in folded for keyword in keywords):
            return role
    return "unclear"


def propose_roles(run_dir: Path, xlsx_artifact) -> list[dict]:
    """Propose one role per column from the ROW-1 header cells of one xlsx
    evidence artifact (D-11): a BVTC header proposes bvtc, a bóc tách/takeoff
    header proposes takeoff, a đặt hàng/order header proposes order, anything
    else stays unclear and waits. The workbook FILENAME is never read — it can
    never set a role, let alone a workbook-wide authority (D-11, T-09-03).
    Roles are written back onto the artifact and returned."""
    run_dir = Path(run_dir)
    path = Path(xlsx_artifact)
    pdfimg.require_run_artifact(run_dir, path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    sheet = str(payload.get("sheet") or "")
    headers: dict[str, str] = {}
    for cell in payload.get("cells") or []:
        match = _CELL_ADDRESS.match(str(cell.get("address") or ""))
        if not match or match.group(2) != "1":
            continue  # header text: row-1 cells only; the engineer can move roles later
        raw = cell.get("raw")
        headers[match.group(1)] = str(raw if raw is not None else cell.get("formula") or "")
    roles = []
    for column in sorted(headers, key=lambda c: (len(c), c)):
        role = _role_for_header(headers[column])
        roles.append(
            {
                "sheet": sheet,
                "column": column,
                "header": headers[column],
                "role": role,
                "status": "unclear" if role == "unclear" else "proposed",
            }
        )
    payload["roles"] = roles
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return roles


def _find_cell(run_dir: Path, cell_id: str):
    """One per-cell xlsx record by id ({sha8}-x-{sheet}-{address}) with its
    artifact path and payload, else None — the id is resolved by scanning the
    run artifacts, never by parsing the id or a filename (D-09)."""
    xlsx_dir = Path(run_dir) / "culvert" / "xlsx"
    if not cell_id or not xlsx_dir.is_dir():
        return None
    for path in sorted(xlsx_dir.glob("*.json")):
        pdfimg.require_run_artifact(run_dir, path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        for cell in payload.get("cells") or []:
            if str(cell.get("id") or "") == cell_id:
                return path, cell, payload
    return None


def _apply_cell_patch(run_dir: Path, found, patches: dict) -> dict:
    """The D-09 human_supplement patch on one per-cell record of a
    no_numeric_cache cell: the human-supplied number is marked origin
    human_supplement with cache_missing_original True and cached stays None —
    never relabelled as the original cache — and it must cite source_locator
    plus a recorded run.json source sha256 or an existing same-run evidence_id
    (an unrecorded citation is a CulvertError, D-09, ING-07). The artifact is
    rewritten and the issue queue refreshed; sibling cells of the same cause
    stay open (D-12)."""
    run_dir = Path(run_dir)
    path, cell, payload = found
    if "conflict_group" in patches and set(patches) != {"conflict_group"}:
        raise CulvertError(
            [
                "conflict_group is its own cell patch: send it as the ONLY patch "
                "key, not mixed with a D-09 supplement (D-16)"
            ]
        )
    if set(patches) == {"conflict_group"}:
        # D-16: an engineer groups this cell with another record's evidence;
        # the grouping is a production note, not a supplement and not an
        # approval — the issue and cached columns are left exactly as they are.
        group = str(patches.get("conflict_group") or "").strip()
        if not group:
            raise CulvertError(["conflict_group must be a non-empty group id (D-16)"])
        cell["conflict_group"] = group
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        group_issues(run_dir)
        cell["artifact"] = str(path)
        return cell
    unknown = [k for k in patches if k not in _SUPPLEMENT_KEYS]
    if unknown:
        raise CulvertError(
            [
                f"unknown cell patch keys: {', '.join(sorted(unknown))}; allowed: "
                + ", ".join(_SUPPLEMENT_KEYS)
            ]
        )
    if patches.get("origin") != "human_supplement":
        raise CulvertError(
            ["a cell patch must carry origin human_supplement (D-09)"]
        )
    if cell.get("issue") != "no_numeric_cache":
        raise CulvertError(
            [
                f"cell {cell.get('id')} has no no_numeric_cache issue to supplement (D-09)"
            ]
        )
    value = _decimal_str(patches.get("value"))
    if value is None:
        raise CulvertError(
            ["--patches.value must be the human-supplied number (D-09)"]
        )
    locator = str(patches.get("source_locator") or "").strip()
    if not locator:
        raise CulvertError(
            ["--patches.source_locator is required for a human_supplement (D-09)"]
        )
    sha = str(patches.get("source_sha256") or "")
    cited_evidence = str(patches.get("evidence_id") or "")
    if sha:
        manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        recorded = {str(r.get("sha256") or "") for r in manifest.get("sources") or []}
        if sha not in recorded:
            raise CulvertError(
                [
                    "source_sha256 "
                    + sha
                    + " is not a recorded run.json source hash; cite a recorded source or a same-run evidence_id (D-09, ING-07)"
                ]
            )
    elif cited_evidence:
        proposal = load_proposal(run_dir, cited_evidence)
        sha = str((proposal.get("locator") or {}).get("sha256") or "")
        if not sha:
            raise CulvertError(
                [
                    f"proposal {cited_evidence} carries no locator sha256 to cite (D-09)"
                ]
            )
    else:
        raise CulvertError(
            [
                "a human_supplement patch cites source_sha256 or a same-run evidence_id (D-09)"
            ]
        )
    cell["value"] = value
    cell["issue"] = None
    cell["origin"] = "human_supplement"
    cell["cache_missing_original"] = True
    cell["source_locator"] = locator
    cell["source_sha256"] = sha
    if cited_evidence:
        cell["evidence_id"] = cited_evidence
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    group_issues(run_dir)
    cell["artifact"] = str(path)
    return cell


# PDF-09/D-06 raster causes that block a quantity calculation until a human
# resolves them; those groups sort first with priority blocks_calc (D-06).
_BLOCKING_CAUSES = (
    "missing_unit",
    "empty_cell",
    "column_alignment",
    "pass1_pass2_differ",
)


def _ocr_issue_cell(cell_id, locator, cause: str) -> dict:
    """One raster evidence cell in the group_issues cell shape (D-12): raster
    reads have no workbook sheet/address — the locator carries the source."""
    return {
        "id": str(cell_id or ""),
        "sheet": "",
        "address": "",
        "locator": dict(locator or {}),
        "issue": str(cause or ""),
    }


def group_issues(run_dir: Path, cells=None) -> dict:
    """Group issue cells into run/culvert/issues.json, one work item per cause
    (D-12): external_ref_unverified groups per missing sheet (the recorded
    missing_sheet), every other issue is one group; each affected cell is
    listed with its own id/sheet/address/locator and status stays waiting —
    resolving one cell (a supplement) re-groups and leaves its siblings open.
    When cells is None the persisted run/culvert/xlsx/*.json artifacts are
    re-read (a supplement edit refreshes this way) AND the raster evidence
    joins the same queue (PDF-09, D-06): grid cells carrying an issue or an
    uncertainty reason group under that cause, and an OCR field proposal is an
    unverified raster read — it groups under its first uncertainty reason or,
    with none recorded, ocr_uncertain. Groups whose cause blocks a quantity
    calculation (missing_unit, empty_cell, column_alignment,
    pass1_pass2_differ) carry priority blocks_calc and sort first; xlsx and
    raster groups both stay (D-06) — nothing is resolved here."""
    run_dir = Path(run_dir)
    if cells is None:
        cells = []
        for path in sorted((run_dir / "culvert" / "xlsx").glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            payload = json.loads(path.read_text(encoding="utf-8"))
            cells.extend(payload.get("cells") or [])
        for path in sorted((run_dir / "culvert" / "grids").glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            payload = json.loads(path.read_text(encoding="utf-8"))
            for cell in payload.get("cells") or []:
                cause = cell.get("issue") or (cell.get("uncertainty") or [None])[0]
                if cause:
                    cells.append(
                        _ocr_issue_cell(cell.get("id"), cell.get("locator"), str(cause))
                    )
        for path in sorted((run_dir / "culvert" / "proposals").glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            payload = json.loads(path.read_text(encoding="utf-8"))
            cause = payload.get("issue") or (payload.get("uncertainty") or [None])[0]
            if not cause and str(payload.get("method") or "") == "ocr":
                cause = "ocr_uncertain"
            if cause:
                cells.append(
                    _ocr_issue_cell(
                        payload.get("evidence_id"), payload.get("locator"), str(cause)
                    )
                )
    groups: dict[str, list[dict]] = {}
    for cell in cells:
        issue = cell.get("issue")
        if not issue:
            continue
        missing = str(cell.get("missing_sheet") or "")
        cause = f"{issue}:{missing}" if issue == "external_ref_unverified" and missing else str(issue)
        groups.setdefault(cause, []).append(cell)
    items = []
    for cause in sorted(groups):
        members = sorted(groups[cause], key=lambda c: (str(c.get("sheet")), str(c.get("address"))))
        item = {
            "cause": cause,
            "cells": [
                {
                    "id": str(c.get("id") or ""),
                    "sheet": str(c.get("sheet") or ""),
                    "address": str(c.get("address") or ""),
                    "locator": dict(c.get("locator") or {}),
                    "issue": str(c.get("issue") or ""),
                }
                for c in members
            ],
            "status": "waiting",
        }
        if cause in _BLOCKING_CAUSES:
            item["priority"] = "blocks_calc"
        items.append(item)
    items.sort(key=lambda it: (0 if it["cause"] in _BLOCKING_CAUSES else 1, it["cause"]))
    payload = {
        "groups": items,
        "issue_count": sum(len(item["cells"]) for item in items),
    }
    target = Path(run_dir) / "culvert" / "issues.json"
    pdfimg.require_run_artifact(run_dir, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


# ---------------------------------------------------------------------------
# PDF-06/D-13 convention tables + D-14/D-16 operand licensing. One evidence
# record — a pdf field proposal, a grid or an xlsx cell — carries a per-region/
# column convention table whose numbers are PROPOSED, never auto-applied, and a
# culvert_operand token licenses exactly the extract-confirmed fields listed at
# approve time. Table numbers never touch tim/datum/AEA helpers (PDF-06).
# ---------------------------------------------------------------------------


def load_evidence(run_dir: Path, evidence_id: str) -> tuple[dict, str, Path]:
    """One evidence record by id (D-16 shared id space): a pdf proposal (kind
    field), a grid (kind grid) or a per-cell xlsx record (kind cell), returned
    with its artifact path. The id is resolved against the run artifacts —
    never by parsing the id or a filename (T-09-03) — and an unknown id errors
    naming the candidates from every store."""
    run_dir = Path(run_dir)
    if not evidence_id:
        raise CulvertError(["--evidence-id is required for culvert evidence ops"])
    eid = str(evidence_id)
    if pdfimg._valid_section_name(eid):
        for kind, sub in (("field", "proposals"), ("grid", "grids")):
            path = run_dir / "culvert" / sub / f"{eid}.json"
            if path.exists():
                pdfimg.require_run_artifact(run_dir, path)
                return json.loads(path.read_text(encoding="utf-8")), kind, path
    found = _find_cell(run_dir, eid)
    if found is not None:
        path, cell, _payload = found
        return cell, "cell", path
    props = (
        sorted(p.stem for p in (run_dir / "culvert" / "proposals").glob("*.json"))
        if (run_dir / "culvert" / "proposals").is_dir()
        else []
    )
    grids = (
        sorted(p.stem for p in (run_dir / "culvert" / "grids").glob("*.json"))
        if (run_dir / "culvert" / "grids").is_dir()
        else []
    )
    cells: list[str] = []
    for path in sorted((run_dir / "culvert" / "xlsx").glob("*.json")) if (
        run_dir / "culvert" / "xlsx"
    ).is_dir() else []:
        pdfimg.require_run_artifact(run_dir, path)
        for c in json.loads(path.read_text(encoding="utf-8")).get("cells") or []:
            cells.append(str(c.get("id") or ""))
    raise CulvertError(
        [
            f"no culvert evidence {eid}; proposals: " + (", ".join(props) or "none")
            + "; grids: " + (", ".join(grids) or "none")
            + "; cells: " + (", ".join(cells[:20]) or "none")
            + (f" (+{len(cells) - 20} more)" if len(cells) > 20 else "")
        ]
    )


def evidence_field_ids(record: dict, kind: str) -> list[str]:
    """The explicit field list of one evidence record (D-14): a field proposal
    carries its own evidence_id (or a stored fields list), a grid its cell ids,
    an xlsx cell its own id."""
    if kind == "grid":
        return [str(c.get("id") or "") for c in (record.get("cells") or []) if c.get("id")]
    if kind == "field":
        return [str(f) for f in (record.get("fields") or [record.get("evidence_id")])]
    return [str(record.get("id") or "")]


def extract_confirmed_fields(run_dir: Path, evidence_id: str, record: dict) -> set[str]:
    """Field ids of one evidence currently covered by a token_valid
    culvert_extract row (D-14): only the listed fields are approved, and fields
    extract-confirmed after an operand approve never widen that license."""
    run_dir = Path(run_dir)
    path = run_dir / "approvals.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    confirmed: set[str] = set()
    for row in rows or []:
        if (
            row.get("gate") == "culvert_extract"
            and str(row.get("evidence_id") or "") == str(evidence_id)
            and row.get("approved") is True
            and token_valid(row, record)
        ):
            confirmed.update(str(f) for f in (row.get("field_ids") or []))
    return confirmed


def conflict_state(run_dir: Path, group_id: str) -> dict:
    """Every record carrying conflict_group == group_id across the pdf
    proposals and the xlsx cells, with the disagreement verdict (D-16): the
    group disagrees when any member still has an open issue or the members hold
    two different normalized values. Both values, raws and locators stay
    stored — this never rewrites, merges or picks a winner."""
    run_dir = Path(run_dir)
    members: list[dict] = []
    proposals = run_dir / "culvert" / "proposals"
    if proposals.is_dir():
        for path in sorted(proposals.glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            data = json.loads(path.read_text(encoding="utf-8"))
            if str(data.get("conflict_group") or "") == group_id:
                members.append(
                    {
                        "kind": "field",
                        "id": str(data.get("evidence_id") or path.stem),
                        "raw": data.get("raw"),
                        "value": data.get("value"),
                        "issue": None,
                        "artifact": str(path),
                    }
                )
    xlsx_dir = run_dir / "culvert" / "xlsx"
    if xlsx_dir.is_dir():
        for path in sorted(xlsx_dir.glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            payload = json.loads(path.read_text(encoding="utf-8"))
            for cell in payload.get("cells") or []:
                if str(cell.get("conflict_group") or "") == group_id:
                    members.append(
                        {
                            "kind": "cell",
                            "id": str(cell.get("id") or ""),
                            "raw": cell.get("raw"),
                            "value": cell.get("value"),
                            "issue": cell.get("issue"),
                            "artifact": str(path),
                        }
                    )
    values = {str(m["value"]) for m in members if m.get("value") is not None}
    reasons: list[str] = []
    if len(values) > 1:
        reasons.append("normalized values differ: " + ", ".join(sorted(values)))
    open_issues = [m for m in members if m.get("issue")]
    if open_issues:
        reasons.append(
            "open issue(s): "
            + ", ".join(f"{m['id']} ({m['issue']})" for m in open_issues)
        )
    return {
        "group": group_id,
        "members": members,
        "disagrees": bool(reasons),
        "reasons": reasons,
    }


def _convention_json_path(run_dir: Path, region_id: str) -> Path:
    """conventions/<region_id>.json, refusing traversal-shaped ids before any
    path is built (T-09-06; _region_json_path shape)."""
    if not pdfimg._valid_section_name(str(region_id)):
        raise CulvertError(
            [
                f"invalid region id {region_id!r}: path separators and '.'/'..' "
                "are refused before any write under conventions/ (T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "conventions" / f"{region_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path


def load_convention(run_dir: Path, region_id: str) -> dict:
    """One stored convention table, refusing an unknown region by naming the
    candidates (load_region shape)."""
    run_dir = Path(run_dir)
    if not region_id:
        raise CulvertError(["--region-id is required for culvert convention ops"])
    path = _convention_json_path(run_dir, str(region_id))
    if not path.exists():
        candidates = (
            sorted(p.stem for p in path.parent.glob("*.json"))
            if path.parent.is_dir()
            else []
        )
        raise CulvertError(
            [
                f"no culvert convention table for region {region_id}; conventions: "
                + (", ".join(candidates) or "none")
            ]
        )
    return json.loads(path.read_text(encoding="utf-8"))


_GROUPING_MARK = re.compile(r"\d{1,3}([.,\s]\d{3})+")
_DIAMETER_SYMBOLS = ("⌀", "Ø", "ø", "Φ", "φ", "∅", "D")


def _propose_column(column_id: str, title, raws: list[str], unit: str) -> dict:
    """One PROPOSED column of the convention table (D-13): unit, decimal/grouping
    marks, diameter symbol and a count flag are proposals for the engineer to
    confirm — every example shows raw -> PROPOSED interpretation and nothing is
    auto-applied to any value."""
    non_empty = [str(r) for r in raws if str(r or "").strip()]
    numeric = [r for r in non_empty if _decimal_str(r) is not None]
    decimal_mark = "unknown"
    for r in numeric:
        if "." in r:
            decimal_mark = "."
            break
    else:
        for r in numeric:
            if "," in r:
                decimal_mark = ","
                break
    grouping = "none"
    for r in numeric:
        match = _GROUPING_MARK.search(r)
        if match:
            grouping = match.group(1)
            break
    diameter = None
    for r in non_empty:
        for symbol in _DIAMETER_SYMBOLS:
            if symbol in r:
                diameter = symbol
                break
        if diameter:
            break
    column = {
        "id": column_id,
        "unit": unit,
        "decimal_mark": decimal_mark,
        "grouping": grouping,
        "diameter_symbol": diameter,
        "count": False,  # a count field is the engineer's call, never auto-set
        "examples": [
            {"raw": r, "interpretation": _decimal_str(r)} for r in non_empty[:6]
        ],
    }
    if title:
        column["label"] = str(title)
    return column


def _convention_columns(record: dict, kind: str) -> list[dict]:
    """The proposed columns of one evidence record's convention table: a grid
    proposes one column per table column (title/unit rows kept verbatim), a
    field proposal or an xlsx cell proposes its single column."""
    if kind == "grid":
        title_row = record.get("title_row") or []
        unit_row = record.get("unit_row") or []
        by_col: dict[int, list[str]] = {}
        for cell in record.get("cells") or []:
            by_col.setdefault(int(cell.get("col") or 0), []).append(
                str(cell.get("raw") or "")
            )
        columns = []
        for col in sorted(by_col):
            unit_raw = unit_row[col].strip() if col < len(unit_row) else ""
            if str(unit_raw or "").strip() in ("mm", "m"):
                unit = str(unit_raw).strip()
            else:
                unit = "unknown"  # only the engineer widens this (D-13)
            columns.append(
                _propose_column(
                    f"col-{col}",
                    title_row[col] if col < len(title_row) else None,
                    by_col[col],
                    unit,
                )
            )
        return columns
    raw = record.get("raw")
    if raw is None and kind == "cell":
        raw = record.get("formula")
    non_empty = [str(raw)] if raw is not None and str(raw).strip() else []
    return [_propose_column("col-1", raw, non_empty, "unknown")]


def propose_conventions(run_dir: Path, region_id: str) -> dict:
    """Propose the per-region/column convention table (PDF-06, D-13) at
    run/culvert/conventions/{region_id}.json: one column per table column (or
    the single field/cell column) with unit in {mm, m, unknown}, decimal/grouping
    marks, a diameter symbol, a count flag and raw -> PROPOSED interpretation
    examples. Nothing is auto-applied, nothing is approved here (D-11) and a
    convention confirm never writes a culvert_extract or culvert_operand row."""
    run_dir = Path(run_dir)
    record, kind, path = load_evidence(run_dir, str(region_id))
    payload = {
        "region_id": str(region_id),
        "kind": kind,
        "columns": _convention_columns(record, kind),
        "exceptions": [],
        "status": "proposed",
        "note": (
            "per-region/column convention proposal (PDF-06, D-13): unit, "
            "decimal/grouping marks, diameter symbol and count are PROPOSED and "
            "examples show raw -> proposed interpretation; confirming this table "
            "approves no value and writes no extract/operand row"
        ),
    }
    target = _convention_json_path(run_dir, str(region_id))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def approve_conventions(
    run_dir: Path,
    region_id: str,
    reviewer: str,
    driver: str = "cli",
    human_evidence: dict | None = None,
) -> dict:
    """The culvert_convention token over the stored convention table (D-13): the
    convention JSON is NOT rewritten — approve does not change content, so
    token_valid keeps checking the current table and a re-proposal alone
    stale-dates the token (MAP-06). No culvert_extract or culvert_operand row is
    written: confirming conventions approves no value (PDF-06)."""
    conv = load_convention(run_dir, str(region_id))
    row = {
        "region_id": str(region_id),
        "summary_hash": summary_hash(conv),
        "approved": True,
        "gate": "culvert_convention",
        "reviewer": reviewer,
    }
    row.update(
        official_provenance(
            "culvert_convention",
            "culvert_convention_approve",
            (
                f"culvert convention table for region {region_id} confirmed; "
                "units/interpretation confirmed, values not approved (D-13)"
            ),
            conv,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return row


#: D-13 closed unit vocabulary for a convention column. A unit is what the
#: SOURCE prints (m3, kg, tấn, Tấm...), so the ASCII foldings the OCR/xlsx
#: token helpers already use are accepted beside the accented form. An
#: unknown name is refused whole — this is the only write path that widens a
#: stored column unit, and it never merges the two _UNIT_TOKENS bindings.
CONVENTION_UNITS = frozenset(
    {
        "mm",
        "cm",
        "m",
        "m2",
        "m²",
        "m3",
        "m³",
        "kg",
        "g",
        "t",
        "tấn",
        "tan",
        "ton",
        "lít",
        "lit",
        "cái",
        "cai",
        "con",
        "chiếc",
        "chiec",
        "tấm",
        "tam",
        "thanh",
        "bộ",
        "bo",
    }
)


def _unit_list(units) -> list:
    """The caller's --units normalized to a list of {column_id?, unit} entries:
    a JSON list or object, or ONE bare unit name (a JSON string or a plain
    token). A malformed shape is a named CulvertError, never a silent skip."""
    if isinstance(units, str):
        text = units.strip()
        try:
            parsed = json.loads(text)
        except ValueError:
            parsed = {"unit": text}
        units = parsed
    if isinstance(units, dict):
        units = [units]
    if not isinstance(units, list) or not units:
        raise CulvertError(
            [
                "--units must be a JSON list of {column_id, unit} (or one unit "
                "name for a single-column table) (D-13)"
            ]
        )
    return units


def set_convention_units(run_dir: Path, region_id: str, units) -> dict:
    """Record the engineer's UNIT on the stored convention table (D-13, 11-05).

    ``units`` is a list of {column_id, unit} (a bare unit name is accepted for
    one single-column table). Every column_id is validated against the stored
    table and every unit against the closed CONVENTION_UNITS set FIRST: an
    unknown name or column refuses the whole call and NOTHING is written. The
    table is then rewritten with a before/after preview per column — a new hash,
    so the culvert_convention token over the old content and every operand view
    hashing that convention go stale (MAP-06, Pitfall 4) — and no ledger row is
    appended: this is an edit, not an approve. approve_conventions is unchanged
    and still rewrites nothing."""
    run_dir = Path(run_dir)
    entries = _unit_list(units)
    conv = load_convention(run_dir, str(region_id))
    columns = [c for c in conv.get("columns") or [] if isinstance(c, dict)]
    known = [str(c.get("id") or c.get("column_id") or "") for c in columns]
    wanted: list[tuple[dict, str]] = []
    errors: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append(
                "each --units entry must be a JSON object {column_id, unit} (D-13)"
            )
            continue
        unit = str(entry.get("unit") or "").strip()
        if unit not in CONVENTION_UNITS:
            errors.append(
                f"unknown unit {unit!r}; units: "
                + ", ".join(sorted(CONVENTION_UNITS))
                + " (D-13: only the engineer widens a stored unit, from this set)"
            )
            continue
        column_id = str(entry.get("column_id") or "")
        if not column_id:
            if len(columns) != 1:
                errors.append(
                    f"a bare unit needs a column_id: region {region_id} has "
                    "columns " + (", ".join(known) or "none") + " (D-13)"
                )
                continue
            wanted.append((columns[0], unit))
            continue
        target = next(
            (c for c in columns if str(c.get("id") or c.get("column_id") or "") == column_id),
            None,
        )
        if target is None:
            errors.append(
                f"unknown column_id {column_id!r}; columns: "
                + (", ".join(known) or "none")
                + " (D-13)"
            )
            continue
        wanted.append((target, unit))
    if errors:
        raise CulvertError(errors)
    preview: list[dict] = []
    for column, unit in wanted:
        before = str(column.get("unit") or "")
        column["unit"] = unit
        preview.append(
            {"column_id": str(column.get("id") or column.get("column_id") or ""),
             "before": before,
             "after": unit}
        )
    path = _convention_json_path(run_dir, str(region_id))
    path.write_text(
        json.dumps(conv, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {
        "region_id": str(region_id),
        "new": conv,
        "preview": preview,
        "new_hash": summary_hash(conv),
        "artifact": str(path),
    }


def _operand_view_path(run_dir: Path, evidence_id: str) -> Path:
    """operands/<evidence_id>.json — the persisted operand-eligible view the
    audit hashes as culvert:operand:{id} (traversal-shaped ids refused,
    T-09-06)."""
    if not pdfimg._valid_section_name(str(evidence_id)):
        raise CulvertError(
            [
                f"invalid evidence id {evidence_id!r} for an operand view path "
                "(T-09-06)"
            ]
        )
    path = Path(run_dir) / "culvert" / "operands" / f"{evidence_id}.json"
    pdfimg.require_run_artifact(run_dir, path)
    return path


def operand_view(run_dir: Path, evidence_id: str, field_ids=None) -> dict:
    """The culvert_operand content binding (D-14/D-16): the CURRENT evidence
    content hash, the CURRENT convention content hash and the explicit field
    list. field_ids=None re-reads the stored view's list, so an audit can
    recompute the hash over today's content and any later edit or re-proposal
    stale-dates the token (MAP-06)."""
    run_dir = Path(run_dir)
    record, kind, path = load_evidence(run_dir, str(evidence_id))
    conv = load_convention(run_dir, str(evidence_id))
    if field_ids is None:
        stored_path = _operand_view_path(run_dir, str(evidence_id))
        stored = (
            json.loads(stored_path.read_text(encoding="utf-8"))
            if stored_path.exists()
            else {}
        )
        field_ids = (stored or {}).get("field_ids") or []
    return {
        "evidence_id": str(evidence_id),
        "evidence_hash": summary_hash(record),
        "convention_hash": summary_hash(conv),
        "field_ids": sorted(str(f) for f in field_ids),
    }


def write_operand_view(run_dir: Path, view: dict) -> Path:
    """Persist the operand-eligible view hashed by the culvert_operand token."""
    path = _operand_view_path(run_dir, str(view.get("evidence_id") or ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(view, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


def _operand_token(
    evidence_id: str,
    view: dict,
    reviewer: str,
    driver: str,
    human_evidence: dict | None = None,
) -> dict:
    """The culvert_operand row shape audit._decision_key reads as
    culvert:operand:{id}, hashed on {evidence, convention, field_ids} — distinct
    from culvert:extract:{id} and areas:confirm (T-09-07)."""
    row = {
        "evidence_id": evidence_id,
        "field_ids": list(view.get("field_ids") or []),
        "summary_hash": summary_hash(view),
        "approved": True,
        "gate": "culvert_operand",
        "reviewer": reviewer,
    }
    row.update(
        official_provenance(
            "culvert_operand",
            "culvert_operand_approve",
            (
                f"culvert operand approval for evidence {evidence_id}: fields "
                f"{', '.join(view.get('field_ids') or [])}"
            ),
            view,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return row


_BATCH_OPS = ("set_value", "set_raw", "drop", "set_conflict_group")


def apply_batch_edits(run_dir: Path, evidence_id: str, patches) -> dict:
    """D-15 batch edit on ONE evidence record: every patch
    {id, op, payload} is validated FIRST — unknown ids or unknown ops error
    naming the candidates and NOTHING is applied — then the patches are applied
    in order to a pdf proposal field, a grid cell or an xlsx cell record, the
    artifact is rewritten (prior tokens go stale, MAP-06) and no ledger row is
    appended: an edit is not an approval. Returns {preview, new_hash, artifact}
    with one before/after entry per patch. Cell values are NOT editable here: a
    cell number change is a D-09 human_supplement with its own citation."""
    run_dir = Path(run_dir)
    if not isinstance(patches, list) or not patches:
        raise CulvertError(
            [
                "--patches batch must be a non-empty JSON list of "
                "{id, op: set_value|set_raw|drop|set_conflict_group, payload} (D-15)"
            ]
        )
    record, kind, path = load_evidence(run_dir, str(evidence_id))
    cell_artifact = None
    if kind == "cell":
        found = _find_cell(run_dir, str(evidence_id))
        cell_artifact, record, payload = found
        targets = {str(record.get("id") or ""): record}
        artifact = cell_artifact  # the whole xlsx evidence file is rewritten
    elif kind == "grid":
        payload = record
        targets = {str(c.get("id") or ""): c for c in (record.get("cells") or [])}
        artifact = path
    else:
        payload = record
        targets = {str(record.get("evidence_id") or ""): record}
        artifact = path
    errors: list[str] = []
    for patch in patches:
        if not isinstance(patch, dict) or str(patch.get("op") or "") not in _BATCH_OPS:
            errors.append(
                f"each patch needs op one of {', '.join(_BATCH_OPS)} (D-15)"
            )
            continue
        patch_id = str(patch.get("id") or "")
        if patch_id not in targets:
            errors.append(
                f"unknown field/cell id {patch_id}; known ids: "
                + (", ".join(sorted(k for k in targets if k)) or "none")
                + " (D-15)"
            )
        elif kind == "cell" and str(patch.get("op")) in ("set_value", "set_raw"):
            errors.append(
                f"cell {patch_id} cannot take {patch.get('op')} in a batch: a cell "
                "number change is a D-09 human_supplement via culvert_edit with "
                "its citation (D-09)"
            )
    if errors:
        raise CulvertError(errors)
    preview: list[dict] = []
    for patch in patches:
        op = str(patch["op"])
        target = targets[str(patch["id"])]
        before = dict(target)
        if op == "set_value":
            target["value"] = str(patch.get("payload"))
        elif op == "set_raw":
            target["raw"] = str(patch.get("payload"))
            target["value"] = _decimal_str(target.get("raw"))
        elif op == "drop":
            target["status"] = "dropped"
        else:  # set_conflict_group
            group = str(patch.get("payload") or "").strip()
            if not group:
                raise CulvertError(
                    [f"set_conflict_group on {patch.get('id')} needs a non-empty group id (D-16)"]
                )
            target["conflict_group"] = group
        preview.append(
            {
                "id": str(patch.get("id")),
                "op": op,
                "before": before,
                "after": dict(target),
            }
        )
    artifact.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {
        "evidence_id": str(evidence_id),
        "kind": kind,
        "preview": preview,
        "new_hash": summary_hash(payload),
        "artifact": str(artifact),
    }