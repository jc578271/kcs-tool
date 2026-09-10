"""Culvert evidence proposals (Phase 09, ING-07, MAP-05, MAP-06).

Raw tokens from vector PDF text become per-word proposal JSONs with locators
in unrotated mediabox space. Nothing here approves, recalibrates or routes
numbers through the nền tim/datum/AEA helpers (PDF-06, D-13): a culvert
proposal is evidence, not a quantity."""

import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pymupdf

from kcs_core import pdfimg
from kcs_core.pdfimg import PdfImgError
from kcs_core.profile import official_provenance, summary_hash
from kcs_core.run import sha256_file

LOCATOR_SPACE = "unrotated_mediabox"

_NUMERIC = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
_PATCH_KEYS = ("value", "raw", "status")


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


def propose_fields(run_dir: Path, source, page: int, rect) -> list[dict]:
    """One evidence proposal per pymupdf word contained in the caller rect
    (D-03): the raw token stays verbatim, numeric tokens also carry a Decimal
    string, and the locator declares unrotated mediabox space. The source is
    never saved and nothing is approved here (D-11)."""
    run_dir = Path(run_dir)
    src = pdfimg.require_recorded_source(run_dir, source)  # WR-02: recorded only
    errors: list[str] = []
    r = pdfimg._rect(rect, errors, "culvert rect")
    if errors:
        raise PdfImgError(errors)
    sha = sha256_file(src)
    doc = pymupdf.open(src)
    try:
        pg = doc[page]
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
        target = _proposal_path(run_dir, evidence_id)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        records.append(record)
    return records


def edit_fields(run_dir: Path, evidence_id: str, patches) -> dict:
    """Rewrite only the named keys (value/raw/status) of one proposal: the
    proposal hash changes so prior tokens go stale, the ledger is untouched and
    extractor_original survives (edit is not an approve, MAP-06, D-15)."""
    run_dir = Path(run_dir)
    if not isinstance(patches, dict) or not patches:
        raise CulvertError(
            ["--patches must be a JSON object with keys: " + ", ".join(_PATCH_KEYS)]
        )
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
    if "raw" in patches and "value" not in patches:
        # the extractor's own mechanical normalisation, not a convention (D-13)
        record["value"] = _decimal_str(record.get("raw"))
    target = _proposal_path(run_dir, evidence_id)
    target.write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return record


def _culvert_token(
    evidence_id: str,
    payload: dict,
    gate: str,
    reviewer: str,
    driver: str,
    approved: bool = True,
    reason: str | None = None,
) -> dict:
    """The row shape classify_decisions reads as current: D-14 provenance
    splatted at ROW level exactly like pdfimg._pdf_token, with evidence_id
    instead of section (MAP-05)."""
    row = {
        "evidence_id": evidence_id,
        "summary_hash": summary_hash(payload),
        "approved": approved,
        "gate": gate,
        "reviewer": reviewer,
    }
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
        )
    )
    return row