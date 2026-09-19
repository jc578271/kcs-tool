"""Independent acceptance measurements (EVAL-01, EVAL-02, EVAL-03, AGY-02,
RUN-02): hold the scoring catalogue that must be locked BEFORE any evaluation,
and write the D-09/D-10 acceptance report.

Design rules:
- A catalogue with no designated hold-out is `accuracy_not_demonstrated` and the
  op is `paused`, never a green zero: a missing sample is a contract label, not a
  score (D-01, D-10).
- Answer cells stay blank until the engineer fills them from the source; no
  extractor reading is ever written as a gold answer (D-02, D-03).
- Matching will be one-to-one and a zero denominator is `cannot_score`, never
  100% — this module only refuses to call an unlocked catalogue a measured pass
  (EVAL-02).
- The catalogue version is content-derived over sources+sha256, regions/fields,
  the matching-rules version, the extractor version, the config version, the
  reviewer, the recheck and the gold sheet — the same set is the same version
  (D-01, the culvert_reconcile._stamp idea).
- No eval framework, job scheduler, web editor, PDF renderer or second numeric
  kernel: this module reuses run/profile/pdfimg/dossier and the existing release
  gate (D-09, D-15). Sources are never copied, never re-baselined, never written.
"""

import json
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

# One core version, imported — never a second version constant (13-PATTERNS).
from kcs_core.golden_gate import CORE_VERSION
from kcs_core.pdfimg import require_run_artifact
from kcs_core.profile import summary_hash
from kcs_core.run import sha256_file

#: The locked matching/normalisation rules the catalogue is scored against.
MATCHING_RULES_VERSION = "requirements-v1.1-acceptance-contract"
#: The acceptance-contract configuration version this catalogue was built under.
CONFIG_VERSION = "v1.1"

#: The D-10 closed label set: the report may print ONLY these, and a technical
#: test name is never evidence for one of them (D-10).
STATUS_LABELS = (
    "not_measured",
    "cannot_score",
    "accuracy_not_demonstrated",
    "below_threshold",
    "measured_pass",
    "pending_host_evidence",
    "preparing",
)

#: Catalogue status -> the D-10 label EVAL-01 prints. `locked` is catalogue
#: vocabulary, not a D-10 label: it maps to measured_pass only once a real score
#: exists (13-03/13-04 own that refinement).
CATALOG_LABELS = {
    "accuracy_not_demonstrated": "accuracy_not_demonstrated",
    "preparing": "preparing",
    "locked": "measured_pass",
}

#: The requirement IDs the acceptance report must open with (D-10).
REQUIREMENT_IDS = ("EVAL-01", "EVAL-02", "EVAL-03", "AGY-02", "RUN-02")

REPORT_HEADERS = ("ID", "Status", "Evidence", "Blockers")
SCORE_HEADERS = (
    "group",
    "kind",
    "exactness",
    "coverage",
    "gt_correct",
    "manual_rate",
    "status",
)
ERROR_HEADERS = (
    "file",
    "page",
    "region",
    "error_class",
    "gold",
    "extractor_original",
    "locator_gold",
    "locator_extractor",
    "image",
)

_NO_HOLD_OUT = (
    "no independent hold-out sources designated: EVAL-01 stays "
    "accuracy_not_demonstrated and is never a measured pass; the engineer "
    "designates vector and real-scan documents before scoring (D-01, D-10)"
)

_NO_RECHECK = (
    "no D-04 recheck recorded: filling the answer sheet is not the recheck — the "
    "engineer makes one separate pass over the answers and the lock records that "
    "person and time (D-04)"
)

_NO_GOLD = (
    "no filled answer sheet ingested yet: the lock ingests the filled workbook, so "
    "run the lock after the engineer has answered every required cell (D-02, D-04)"
)


class EvalError(Exception):
    """Domain error with an errors: list[str] (same shape as GoldenGateError, so
    ops._error_envelope reads it the same way)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


# ---------------------------------------------------------------------------
# paths and the new-file ladder
# ---------------------------------------------------------------------------


def catalog_path(run_dir) -> Path:
    """run/eval/catalog.json — the scoring catalogue of this run."""
    return Path(run_dir) / "eval" / "catalog.json"


def _load_json(path: Path) -> dict | None:
    """Load a UTF-8 JSON artefact; None when absent (ops._load_json shape)."""
    path = Path(path)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _refuse_eval_xlsx(run_dir, path) -> Path:
    """The eval-local new-file ladder (T-13-01, T-13-07), run before any writer:
    the target must resolve under the run directory, must not be a `.xlsm` (the
    KCS template route is Excel COM, never openpyxl) and must not already exist —
    a corrected artefact is a NEW versioned file, never an overwrite (D-16).

    culvert_output._refuse_target is deliberately not reused: `kind` here is not
    a culvert workbook kind and that ladder would need a DRAFT stem rule."""
    out_path = require_run_artifact(run_dir, Path(path))
    if out_path.suffix.lower() == ".xlsm":
        raise EvalError(
            [f"{out_path.suffix} is refused: an eval artefact is a new non-macro "
             f"file and a KCS xlsm is only ever written through Excel COM: {out_path} "
             "(T-13-07)"]
        )
    if out_path.exists():
        raise EvalError(
            [f"eval artefact already exists: {out_path}; a corrected artefact is a "
             "new versioned file (D-16)"]
        )
    return out_path


# ---------------------------------------------------------------------------
# the scoring catalogue (EVAL-01)
# ---------------------------------------------------------------------------


def _recheck_identity(recheck) -> dict | None:
    """The hashed half of the D-04 recheck: WHO rechecked. The timestamp is kept
    in catalog.json for the audit trail but is an event, not content — the same
    answers rechecked by the same person are the same catalogue (D-01)."""
    reviewer = recheck.get("reviewer") if isinstance(recheck, dict) else None
    return {"reviewer": reviewer} if reviewer else None


def _catalog_body(stored: dict) -> dict:
    """The hashed identity body (D-01) — no status/version/blockers, and the
    hold-out list is the engineer's, never a copy of run.json sources.

    The lock extends the same set with the gold content, so the answers that were
    locked are part of the identity: change one and the stored lock stops matching
    its own body."""
    return {
        "sources": list(stored.get("sources") or []),
        "regions": list(stored.get("regions") or []),
        "matching_rules_version": MATCHING_RULES_VERSION,
        "extractor_version": CORE_VERSION,
        "config_version": stored.get("config_version") or CONFIG_VERSION,
        "reviewer": stored.get("reviewer"),
        "recheck": _recheck_identity(stored.get("recheck")),
        "gold_sheet": stored.get("gold_sheet"),
        "gold": list(stored.get("gold") or []),
    }


def _catalog_state(body: dict, stored: dict) -> tuple[str, list[str]]:
    """The status and blockers for this body.

    A stored `locked` survives only while the body still hashes to the version it
    was locked at — change the sources, the regions, the reviewer or the rules
    and the catalogue drops back to preparing/accuracy_not_demonstrated
    (D-01)."""
    if stored.get("status") == "locked" and stored.get("version") == (
        f"locked-{summary_hash(body)[:12]}"
    ):
        return "locked", list(stored.get("blockers") or [])
    if not body["sources"]:
        return "accuracy_not_demonstrated", [_NO_HOLD_OUT]
    return "preparing", [
        "the scoring catalogue is not locked yet: a separate named recheck and "
        "filled gold answers are required before lock (D-04)"
    ]


def _stamp(status: str, body: dict, blockers: list, stored: dict | None = None) -> dict:
    """The body with its status and content-derived version (culvert_reconcile.
    _stamp shape): re-preparing an unchanged catalogue rewrites one identical
    artefact instead of minting a version nobody can distinguish.

    Merged over `stored` so the audit-only keys survive a rewrite, and the version
    is computed from the IDENTITY body alone — which keeps it verifiable from the
    payload it was written into (the recheck's timestamp is recorded, not hashed)."""
    payload = {**(stored or {}), **body}
    recheck = (stored or {}).get("recheck")
    if recheck:
        payload["recheck"] = recheck
    payload["status"] = status
    payload["version"] = f"{status}-{summary_hash(body)[:12]}"
    payload["blockers"] = list(blockers)
    return payload


def prepare_catalog(run_dir) -> dict:
    """Write (or refresh) `run/eval/catalog.json` and return its payload.

    It designates nothing, locks nothing and copies nothing: the hold-out list is
    the engineer's decision recorded by a later step, and an empty list is the
    honest `accuracy_not_demonstrated` state rather than a zero score (D-01,
    D-02). Source bytes are never read for content and never written."""
    from kcs_core.dossier import _write_json_atomic  # lazy: dossier<->eval cycle

    run_dir = Path(run_dir)
    path = require_run_artifact(run_dir, catalog_path(run_dir))
    stored = _load_json(path) or {}
    body = _catalog_body(stored)
    status, blockers = _catalog_state(body, stored)
    payload = _stamp(status, body, blockers, stored=stored)
    _write_json_atomic(path, payload)
    return payload


def catalog_label(status: str) -> str:
    """The D-10 label EVAL-01 prints for a catalogue status (D-10). A missing or
    unknown status is the empty-hold-out case and never a pass."""
    return CATALOG_LABELS.get(str(status or ""), "accuracy_not_demonstrated")


def requirement_rows(run_dir) -> list[dict]:
    """The D-10 per-requirement head the acceptance report OPENS with: conclusion,
    evidence and blockers for EVAL-01, EVAL-02, EVAL-03, AGY-02 and RUN-02.

    Nothing measured yet is `not_measured`, not a bare PASS, and no pytest name is
    ever cited as evidence (D-10). A missing catalog.json IS the empty-hold-out
    case."""
    run_dir = Path(run_dir)
    stored = _load_json(catalog_path(run_dir)) or {}
    catalog_status = str(stored.get("status") or "accuracy_not_demonstrated")
    label = catalog_label(catalog_status)
    blockers = list(stored.get("blockers") or [])
    if label == "accuracy_not_demonstrated" and not blockers:
        blockers = [_NO_HOLD_OUT]
    rows = [
        {
            "id": "EVAL-01",
            "status": label,
            "evidence": (
                f"run/eval/catalog.json status {catalog_status}, version "
                f"{stored.get('version') or 'none'}"
            ),
            "blockers": blockers,
        }
    ]
    for req in REQUIREMENT_IDS[1:]:
        rows.append(
            {
                "id": req,
                "status": "not_measured",
                "evidence": "no measurement recorded yet by this run's artefacts",
                "blockers": ["-"],
            }
        )
    return rows


# ---------------------------------------------------------------------------
# D-01 designate + D-02/D-03 the engineer's answer sheet
# ---------------------------------------------------------------------------

#: The closed group vocabulary: a table read out of an embedded image is `scan`
#: even on a file that also carries vector text (EVAL-02, 13-CONTEXT).
GROUPS = ("vector", "scan")

#: The engineer-facing answer-sheet header (D-03): field identity, where to look
#: in the source, then the answer cells the engineer fills from the source.
GOLD_HEADERS = (
    "field_id",
    "source",
    "page",
    "region",
    "value",
    "unit",
    "component",
    "notes",
)
GOLD_SHEET_TITLE = "Phiếu đáp án"

#: The development set was already used to tune the extractor, so it can never be
#: the independent hold-out (13-CONTEXT, D-01).
_DEVELOPMENT_MARK = "km122"


def gold_path(run_dir) -> Path:
    """run/eval/gold.json — the answers ingested from the filled sheet."""
    return Path(run_dir) / "eval" / "gold.json"


def gold_sheet_rel(run_dir, sheet) -> str:
    """The run-relative, forward-slash path recorded on catalog.gold_sheet — the
    form the lock reads back, on every platform."""
    return str(Path(sheet).relative_to(Path(run_dir).resolve())).replace("\\", "/")


def load_catalog(run_dir) -> dict:
    """The stored catalogue payload, or `{}` when never prepared. A read, never a
    re-stamp: a caller reports the recorded blockers instead of a fresh guess."""
    return _load_json(catalog_path(run_dir)) or {}


def _text(value) -> str:
    """A sheet cell as text. A float cell becomes its shortest string (10.0 ->
    "10") so a number typed in Excel never carries an IEEE float into a golden
    comparison (D-05)."""
    if value is None:
        return ""
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else repr(value)
    return str(value)


def _is_development_path(path: Path) -> bool:
    """The KM122 set is the development corpus. Decided on the path text alone —
    the tool reads no document to classify it."""
    return _DEVELOPMENT_MARK in str(path).lower()


def _seed_region(src: Path, group: str, index: int, field_id: str) -> dict:
    """One page-level region/field per designated source, so the answer sheet
    always has a row the engineer answers from the source (D-02). The page is left
    blank: the tool has not opened the document here and will not claim a page it
    never looked at."""
    region_id = f"src-{index}"
    return {
        "region_id": region_id,
        "source": str(src),
        "page": None,
        "group": group,
        "fields": [
            {
                "field_id": field_id,
                "source": str(src),
                "page": None,
                "region": region_id,
                "group": group,
                "scored": True,
            }
        ],
    }


def designate_sources(run_dir, paths, group: str, role: str = "holdout") -> dict:
    """Designate the independent hold-out sources of this run (EVAL-01, D-01).

    Each path is hashed with `run.sha256_file` and recorded on `catalog.sources`
    with its file type and group — the file is NOT copied, is never read for
    content and is never written. Each new source seeds one page-level
    region/field so the answer sheet has a row per source the engineer checks
    against the source itself (D-02).

    A KM122 path is recorded only with `role="development"`: it was used to tune
    the extractor, and silently relabelling it as the hold-out would turn a tuned
    corpus into a fake independent sample (D-01, T-13-02).

    Afterwards the catalogue is `preparing` with blockers until lock: designating
    measures nothing and approves nothing (D-01, D-04)."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    if group not in GROUPS:
        raise EvalError([f"group must be one of {list(GROUPS)}: {group!r}"])
    path = require_run_artifact(run_dir, catalog_path(run_dir))
    stored = _load_json(path) or {}
    sources = list(stored.get("sources") or [])
    regions = list(stored.get("regions") or [])
    seen = {str(rec.get("path")) for rec in sources}
    next_field = sum(len(region.get("fields") or []) for region in regions)
    errors: list[str] = []
    for raw in paths or []:
        candidate = Path(raw)
        if not candidate.is_file():
            errors.append(f"designated hold-out is not a file: {candidate}")
            continue
        src = candidate.resolve()
        if _is_development_path(src) and role != "development":
            errors.append(
                f"{src} is the KM122 development set; it can only be designated "
                "with role development and is never the independent hold-out "
                "(D-01, T-13-02)"
            )
            continue
        if str(src) in seen:
            continue
        seen.add(str(src))
        next_field += 1
        sources.append(
            {
                "path": str(src),
                "sha256": sha256_file(src),
                "file_type": src.suffix.lstrip(".").upper(),
                "group": group,
                "role": role,
            }
        )
        regions.append(
            _seed_region(src, group, len(regions) + 1, f"f-{next_field}")
        )
    if errors:
        raise EvalError(errors)

    body = _catalog_body(stored)
    body["sources"] = sources
    body["regions"] = regions
    status, blockers = _catalog_state(body, stored)
    payload = _stamp(status, body, blockers, stored=stored)
    _write_json_atomic(path, payload)
    return payload


def _gold_rows(catalog: dict) -> list[dict]:
    """One row per catalogue region/field — the rows the engineer answers (D-02).
    Only the identity columns are populated; a source that somehow carries no
    declared region still gets a page-level row so there is somewhere to answer."""
    rows: list[dict] = []
    for region in catalog.get("regions") or []:
        for field in region.get("fields") or []:
            rows.append(
                {
                    "field_id": str(field.get("field_id") or f"f-{len(rows) + 1}"),
                    "source": str(field.get("source") or region.get("source") or ""),
                    "page": _text(field.get("page")),
                    "region": str(
                        field.get("region") or region.get("region_id") or ""
                    ),
                }
            )
    if not rows:
        for index, rec in enumerate(catalog.get("sources") or [], 1):
            rows.append(
                {
                    "field_id": f"f-{index}",
                    "source": str(rec.get("path") or ""),
                    "page": "",
                    "region": "",
                }
            )
    return rows


def write_gold_sheet(run_dir, out_path=None) -> Path:
    """Write the engineer's answer sheet as a NEW workbook (D-02, D-03).

    The eight columns are the whole contract: identity (field_id, source, page,
    region) and the answer cells (value, unit, component, notes). The answer cells
    are written EMPTY. The engineer reads the source and fills them — no extractor
    reading is written in, not even as a suggestion, because a pre-filled sheet
    would make the extractor the judge of its own answers.

    The target is a new file under the run directory (an existing one is refused,
    D-16). Its run-relative path is recorded on `catalog.gold_sheet` so the lock
    later ingests exactly this workbook."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    out_path = _refuse_eval_xlsx(
        run_dir, out_path or (run_dir / "eval" / "gold.xlsx")
    )
    stored = _load_json(catalog_path(run_dir)) or {}
    wb = Workbook()
    ws = _open_sheet(wb, GOLD_SHEET_TITLE, GOLD_HEADERS, first=True)
    for row in _gold_rows(stored):
        ws.append(
            [row["field_id"], row["source"], row["page"], row["region"], "", "", "", ""]
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    wb.close()

    body = _catalog_body(stored)
    body["gold_sheet"] = gold_sheet_rel(run_dir, out_path)
    status, blockers = _catalog_state(body, stored)
    _write_json_atomic(
        catalog_path(run_dir), _stamp(status, body, blockers, stored=stored)
    )
    return out_path


def _locator(rec: dict) -> str:
    """Where in the SOURCE this answer came from (D-11): the parts the engineer
    filled, joined for the report's locator column."""
    parts = [part for part in (rec.get("source", ""), rec.get("region", "")) if part]
    if rec.get("page"):
        parts.insert(1, f"page {rec['page']}")
    return " | ".join(parts) or rec.get("field_id", "")


def ingest_gold_sheet(run_dir, xlsx_path) -> Path:
    """Read the FILLED answer sheet back into `run/eval/gold.json` (D-02, D-03).

    Only what the engineer typed becomes an answer: an empty answer cell stays
    unanswered — never zero, never a value this tool supplied — and a row without a
    field_id is not a field. The workbook is opened read-only and never written, so
    the engineer's sheet stays theirs to correct (D-16)."""
    from openpyxl import load_workbook

    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    src = require_run_artifact(run_dir, Path(xlsx_path))
    wb = load_workbook(str(src), read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        headers = [str(c.value) for c in next(ws.iter_rows(min_row=1, max_row=1))]
        fields = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            rec = {head: _text(value) for head, value in zip(headers, row)}
            if not rec.get("field_id"):
                continue
            fields.append(
                {
                    **{head: rec.get(head, "") for head in GOLD_HEADERS},
                    "locator": _locator(rec),
                }
            )
    finally:
        wb.close()
    out = require_run_artifact(run_dir, gold_path(run_dir))
    _write_json_atomic(out, {"fields": fields})
    return out


def gold_sheet_path(run_dir) -> Path:
    """The workbook the lock ingests: the one write_gold_sheet recorded, else the
    default run/eval/gold.xlsx. Never a second guess at which answers count."""
    recorded = (load_catalog(run_dir).get("gold_sheet") or "").strip()
    if not recorded:
        return Path(run_dir) / "eval" / "gold.xlsx"
    candidate = Path(recorded)
    return candidate if candidate.is_absolute() else Path(run_dir) / candidate


def _verify_catalog_sources(stored: dict) -> None:
    """Re-read every designated hold-out hash and fail closed, the way
    run.verify_sources does: a source that moved or vanished is
    `source_hash_mismatch`, and the stored sha256 is NEVER re-baselined onto the
    changed file (D-01, T-13-04)."""
    errors = [
        f"source_hash_mismatch: designated hold-out is missing: {rec.get('path')} (D-01)"
        for rec in stored.get("sources") or []
        if not Path(str(rec.get("path") or "")).is_file()
    ]
    for rec in stored.get("sources") or []:
        path = Path(str(rec.get("path") or ""))
        if path.is_file() and sha256_file(path) != rec.get("sha256"):
            errors.append(
                f"source_hash_mismatch: {path} changed after it was designated; the "
                "stored sha256 is never re-baselined (D-01, T-13-04)"
            )
    if errors:
        raise EvalError(errors)


def _lock_blockers(body: dict, gold: dict | None) -> list[str]:
    """Everything still standing between this catalogue and a lock (D-01, D-04).
    A missing hold-out, a missing recheck, an un-ingested sheet and every
    still-empty required answer cell are named, so a paused lock says exactly what
    is missing instead of looking mostly done."""
    blockers: list[str] = []
    if not body["sources"]:
        blockers.append(_NO_HOLD_OUT)
    if not body.get("recheck"):
        blockers.append(_NO_RECHECK)
    if gold is None:
        blockers.append(_NO_GOLD)
        return blockers
    answers = {
        str(field.get("field_id") or ""): field for field in gold.get("fields") or []
    }
    empty = [
        str(field.get("field_id"))
        for region in body["regions"]
        for field in region.get("fields") or []
        if field.get("scored", True)
        and not _text((answers.get(str(field.get("field_id") or "")) or {}).get("value"))
    ]
    if empty:
        blockers.append(
            f"{len(empty)} required answer cell(s) are still empty in the filled "
            f"sheet: {', '.join(empty)} — the lock is paused, not ok (D-02, D-04)"
        )
    return blockers


def record_recheck(run_dir, reviewer) -> dict:
    """Record the D-04 recheck: the separate pass the engineer makes over the
    answers before the lock, named by the person who made it and stamped when.

    Filling the sheet is not this step, this does not lock anything and it does not
    set human_confirmed: it is one recorded fact (D-04)."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    path = require_run_artifact(run_dir, catalog_path(run_dir))
    stored = _load_json(path) or {}
    stored["recheck"] = {
        "reviewer": str(reviewer),
        "at": datetime.now().astimezone().isoformat(),
    }
    body = _catalog_body(stored)
    status, blockers = _catalog_state(body, stored)
    payload = _stamp(status, body, blockers, stored=stored)
    _write_json_atomic(path, payload)
    return payload


def lock_catalog(run_dir, reviewer) -> dict:
    """Lock the scoring catalogue: the hold-out and its answers are fixed by
    content and the run may be scored against them (EVAL-01, D-01, D-04).

    A lock needs a recorded recheck, an ingested filled sheet, an answer in every
    scored field and hold-out bytes that still hash to what was designated. On
    refusal the catalogue is rewritten as `preparing` with the blockers that
    stopped it and an EvalError is raised — nothing is half-locked. A source that
    moved raises before anything is written, exactly like run.verify_sources, and
    the stored sha256 is never re-baselined (T-13-04).

    The version is content-derived over the sources+sha256, the regions/fields, the
    matching-rules version, the extractor version, the config version, the reviewer
    and the gold content: change any of them and the stored lock stops matching its
    own body (D-01)."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    stored = _load_json(catalog_path(run_dir)) or {}
    _verify_catalog_sources(stored)
    gold = _load_json(gold_path(run_dir))
    body = _catalog_body(stored)
    body["gold"] = list((gold or {}).get("fields") or [])
    blockers = _lock_blockers(body, gold)
    if blockers:
        _write_json_atomic(
            catalog_path(run_dir),
            _stamp("preparing", _catalog_body(stored), blockers, stored=stored),
        )
        raise EvalError(
            [
                "the scoring catalogue stays preparing: the lock needs a named "
                "recheck, answers in every required cell and unchanged hold-out "
                "sources (D-01, D-04)",
                *blockers,
            ]
        )
    body["reviewer"] = str(reviewer)
    payload = _stamp("locked", body, [], stored=stored)
    _write_json_atomic(catalog_path(run_dir), payload)
    return payload


# ---------------------------------------------------------------------------
# the acceptance report (D-09, D-10, D-11, D-12)
# ---------------------------------------------------------------------------


def _open_sheet(wb: Workbook, title: str, headers, first: bool):
    """A new sheet with its header row, landscape A3 and a fitting print area —
    the culvert_output._sheet shape minus its DRAFT banner (an acceptance report
    is never a DRAFT workbook and carries no DRAFT claim)."""
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(list(headers))
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = 8  # A3
    ws.page_setup.fitToWidth = 1
    last_col = get_column_letter(max(ws.max_column, 1))
    ws.print_area = f"A1:{last_col}{max(ws.max_row, 1)}"
    return ws


def _render_markdown(run_dir: Path, rows: list[dict], generated: str) -> str:
    """The D-09/D-10 Markdown: the per-requirement table IS the opening section, so
    the first thing a reader sees is conclusion + evidence + blockers per
    requirement, never one word PASS (D-10)."""
    lines = [
        "# Báo cáo nghiệm thu / Acceptance report (D-09, D-10)",
        "",
        f"- Run: {run_dir.name}",
        f"- Generated: {generated}",
        "",
        "## Trạng thái từng yêu cầu / Per-requirement status",
        "",
        "| " + " | ".join(REPORT_HEADERS) + " |",
        "| " + " | ".join("---" for _ in REPORT_HEADERS) + " |",
    ]
    for row in rows:
        lines.append(
            f"| {row['id']} | {row['status']} | {row['evidence']} | "
            f"{'; '.join(row['blockers'])} |"
        )
    lines += [
        "",
        "## Ghi chú",
        "",
        "- Kết luận chỉ nằm ở bảng trên; không có chữ PASS chung và không lấy "
        "test kỹ thuật xanh thay nghiệm thu (D-10).",
        "- Điểm chi tiết và bảng lỗi theo file/trang/vùng nằm trong workbook cạnh "
        "báo cáo này (D-11, D-12).",
        "- Không xuất PDF cho chính báo cáo đánh giá (D-09).",
        "",
    ]
    return "\n".join(lines)


def write_report(run_dir, md_path=None, xlsx_path=None) -> dict:
    """Write the acceptance report as a NEW Markdown file plus a NEW `.xlsx`.

    Markdown opens with the D-10 per-requirement table and its encoding is utf-8
    (Vietnamese run names and headers survive, T-13-06). The workbook carries the
    same Trạng thái rows, an EMPTY Điểm header row the scorer fills later, and a
    headers-only Lỗi sheet grouped by file/page/region with the gold ↔ extractor ↔
    locator columns (D-10, D-11, D-12). No PDF is produced for this report
    (D-09)."""
    run_dir = Path(run_dir)
    md_path = _refuse_eval_xlsx(run_dir, md_path or (run_dir / "eval" / "report.md"))
    xlsx_path = _refuse_eval_xlsx(
        run_dir, xlsx_path or (run_dir / "eval" / "report.xlsx")
    )
    rows = requirement_rows(run_dir)
    generated = datetime.now().astimezone().isoformat()

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(_render_markdown(run_dir, rows, generated), encoding="utf-8")

    wb = Workbook()
    status_ws = _open_sheet(wb, "Trạng thái", REPORT_HEADERS, first=True)
    for row in rows:
        status_ws.append(
            [row["id"], row["status"], row["evidence"], "; ".join(row["blockers"])]
        )
    _open_sheet(wb, "Điểm", SCORE_HEADERS, first=False)
    _open_sheet(wb, "Lỗi", ERROR_HEADERS, first=False)
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(xlsx_path))
    wb.close()

    return {
        "generated_at": generated,
        "markdown": str(md_path),
        "workbook": str(xlsx_path),
        "requirements": {row["id"]: row["status"] for row in rows},
    }
