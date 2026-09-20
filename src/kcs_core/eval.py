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
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pymupdf
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

# One core version, imported — never a second version constant (13-PATTERNS).
from kcs_core.golden_gate import CORE_VERSION
from kcs_core.pdfimg import require_run_artifact
from kcs_core.profile import summary_hash
from kcs_core.run import sha256_file, slugify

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
            [
                f"{out_path.suffix} is refused: an eval artefact is a new non-macro "
                f"file and a KCS xlsm is only ever written through Excel COM: {out_path} "
                "(T-13-07)"
            ]
        )
    if out_path.exists():
        raise EvalError(
            [
                f"eval artefact already exists: {out_path}; a corrected artefact is a "
                "new versioned file (D-16)"
            ]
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


def _score_row(run_dir: Path) -> dict:
    """The D-10 EVAL-02 row: the CURRENT score's own overall status.

    A run with no `run/eval/scores.json` has measured nothing and keeps the 13-01
    tracer value `not_measured` — the existence of a report is not a measurement.
    A status outside the D-10 closed label set is clamped to `not_measured`
    rather than printed: the report may only carry contract labels (D-10)."""
    scores = _load_json(score_path(run_dir))
    status = _as_text((scores or {}).get("status"))
    if not scores or status not in STATUS_LABELS:
        return {
            "id": "EVAL-02",
            "status": "not_measured",
            "evidence": "no run/eval/scores.json: this run has not scored its hold-out",
            "blockers": ["-"],
        }
    blocked = [
        f"{group}: {record.get('status')}"
        for group, record in (scores.get("groups") or {}).items()
        if record.get("status") != "measured_pass"
    ]
    return {
        "id": "EVAL-02",
        "status": status,
        "evidence": f"run/eval/scores.json status {status}",
        "blockers": blocked or ["-"],
    }


def _reference_row(run_dir: Path) -> dict:
    """The D-10 EVAL-03 row: the EXISTING release gate, through one call.

    The export id is the one the last approved `culvert_release` decision names —
    a run with no such decision has no staged set to verify, so EVAL-03 keeps the
    13-01 tracer value rather than borrowing a pass from the report."""
    from kcs_core import culvert_output  # lazy: eval<->output import order

    export_id = culvert_output.released_export_id(run_dir)
    verdict = unresolved_critical(run_dir, export_id)
    return {
        "id": "EVAL-03",
        "status": verdict["status"],
        "evidence": verdict["evidence"],
        "blockers": verdict["blockers"] or ["-"],
    }


def requirement_rows(run_dir) -> list[dict]:
    """The D-10 per-requirement head the acceptance report OPENS with: conclusion,
    evidence and blockers for EVAL-01, EVAL-02, EVAL-03, AGY-02 and RUN-02.

    Nothing measured yet is `not_measured`, not a bare PASS, and no pytest name is
    ever cited as evidence (D-10). A missing catalog.json IS the empty-hold-out
    case, and the EVAL-02/EVAL-03 cells are DERIVED from this run's own artefacts
    (scores.json and the release gate) rather than left at the 13-01 tracer
    value.

    The AGY-02 and RUN-02 cells are derived the same way (WR-01): AGY-02 from
    `run/eval/host_log.json`, RUN-02 from the `run/eval/parity.json` that
    op_eval_parity persists. The host-log extract is `pending_host_evidence` and
    NEVER `measured_pass` — the existence of an extract is not a live AGY case
    (D-10, T-13-11-03)."""
    run_dir = Path(run_dir)
    stored = _load_json(catalog_path(run_dir)) or {}
    catalog_status = str(stored.get("status") or "accuracy_not_demonstrated")
    label = catalog_label(catalog_status)
    blockers = list(stored.get("blockers") or [])
    if label == "accuracy_not_demonstrated" and not blockers:
        blockers = [_NO_HOLD_OUT]
    return [
        {
            "id": "EVAL-01",
            "status": label,
            "evidence": (
                f"run/eval/catalog.json status {catalog_status}, version "
                f"{stored.get('version') or 'none'}"
            ),
            "blockers": blockers,
        },
        _score_row(run_dir),
        _reference_row(run_dir),
        _host_log_row(run_dir),
        _parity_row(run_dir),
    ]


def _host_log_row(run_dir: Path) -> dict:
    """The D-10 AGY-02 row: this run's host-log extract, and only its existence.

    An extract at `run/eval/host_log.json` is `pending_host_evidence` whatever it
    holds — even zero `call_mcp_tool` rows: the extract proves the host's own call
    record was REACHABLE, not that a live AGY case ran with host screenshots and a
    CLI parity table. It is never `measured_pass` (WR-01, AGY-02, D-10,
    T-13-11-03). A run with no extract measured nothing."""
    extract = _load_json(host_log_path(run_dir))
    if extract is None:
        return {
            "id": "AGY-02",
            "status": "not_measured",
            "evidence": (
                "no run/eval/host_log.json: this run recorded no host-log extract"
            ),
            "blockers": ["-"],
        }
    return {
        "id": "AGY-02",
        "status": "pending_host_evidence",
        "evidence": (
            f"run/eval/host_log.json: extraction_kind "
            f"{_as_text(extract.get('extraction_kind')) or 'none'}, "
            f"{len(extract.get('rows') or [])} row(s)"
        ),
        "blockers": [
            "the host-log extract is not acceptance: a live AGY case with host "
            "screenshots and its CLI parity table is still outstanding (AGY-02, D-10)"
        ],
    }


def _parity_row(run_dir: Path) -> dict:
    """The D-10 RUN-02 row: the D-08 step parity table op_eval_parity persisted.

    The TABLE decides the cell, never a total: equal steps are `measured_pass`, a
    divergence stays `pending_host_evidence` with the FIRST diverging step named in
    the blockers, and a run that compared nothing is `not_measured` (WR-01, RUN-02,
    D-10).

    `n_steps` is read BEFORE `match` and a missing or unreadable count reads as 0:
    two empty recorded lists compare as a match with `n_steps` 0, and a waiting
    comparison must never print the D-10 pass cell because a truthy `match` flag
    happens to ride on it (CR-03, D-10, T-13-12-01)."""
    table = _load_json(parity_path(run_dir))
    if table is None:
        return {
            "id": "RUN-02",
            "status": "not_measured",
            "evidence": (
                "no run/eval/parity.json: this run compared no cli/mcp step lists"
            ),
            "blockers": ["-"],
        }
    try:
        n_steps = int(table.get("n_steps"))
    except (TypeError, ValueError):
        n_steps = 0
    if n_steps <= 0:
        return {
            "id": "RUN-02",
            "status": "not_measured",
            "evidence": (
                "run/eval/parity.json: 0 step(s) recorded, so the cli and mcp "
                "drivers compared nothing"
            ),
            "blockers": ["-"],
        }
    if table.get("match"):
        return {
            "id": "RUN-02",
            "status": "measured_pass",
            "evidence": (
                f"run/eval/parity.json: {table.get('n_steps')} step(s) agree between "
                "the cli and mcp drivers"
            ),
            "blockers": ["-"],
        }
    diverging = _as_text(table.get("diverging_step")) or "unknown"
    return {
        "id": "RUN-02",
        "status": "pending_host_evidence",
        "evidence": (
            f"run/eval/parity.json: the drivers diverge at step {diverging} "
            f"({table.get('n_steps')} step(s) compared)"
        ),
        "blockers": [f"diverging_step: {diverging}"],
    }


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
        regions.append(_seed_region(src, group, len(regions) + 1, f"f-{next_field}"))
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
                    "region": str(field.get("region") or region.get("region_id") or ""),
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
    out_path = _refuse_eval_xlsx(run_dir, out_path or (run_dir / "eval" / "gold.xlsx"))
    stored = _load_json(catalog_path(run_dir)) or {}
    wb = Workbook()
    ws = _open_sheet(wb, GOLD_SHEET_TITLE, GOLD_HEADERS, first=True)
    for row in _gold_rows(stored):
        ws.append([row["field_id"], row["source"], row["page"], row["region"], "", "", "", ""])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    wb.close()

    body = _catalog_body(stored)
    body["gold_sheet"] = gold_sheet_rel(run_dir, out_path)
    status, blockers = _catalog_state(body, stored)
    _write_json_atomic(catalog_path(run_dir), _stamp(status, body, blockers, stored=stored))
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
    answers = {str(field.get("field_id") or ""): field for field in gold.get("fields") or []}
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


def lock_catalog(run_dir, reviewer, human_evidence=None) -> dict:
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
    own body (D-01).

    human_evidence (AGY-02, D-05) records HOW the lock decision was made, beside
    the reviewer: an audit key like the recheck, never part of the hashed identity
    body. It goes through the one guard in profile.validate_human_evidence, so a
    hand-built human_confirmed=true with no host round-trip raises here too."""
    from kcs_core.dossier import _write_json_atomic
    from kcs_core.profile import validate_human_evidence

    run_dir = Path(run_dir)
    if human_evidence is not None:
        validate_human_evidence(human_evidence)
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
    if human_evidence is not None:
        payload["human_evidence"] = human_evidence
    _write_json_atomic(catalog_path(run_dir), payload)
    return payload


# ---------------------------------------------------------------------------
# EVAL-02: the scorer over extractor_original and the locked gold answers
# ---------------------------------------------------------------------------

#: The locked acceptance thresholds (EVAL-02): per group and SIMULTANEOUS — a
#: group passes only when exactness AND coverage BOTH reach its threshold. Decimal
#: strings, never floats, and the accompanying metrics never relax that AND.
THRESHOLDS = {
    "vector": {"exactness": "0.98", "coverage": "0.80"},
    "scan": {"exactness": "0.95", "coverage": "0.70"},
}

#: The D-11/D-12 closed error vocabulary: one error row carries exactly one of
#: these, so the report's class column is a closed set rather than free text.
ERROR_CLASSES = (
    "number",
    "unit",
    "component",
    "row_col",
    "locator",
    "extra_proposal",
    "duplicate_proposal",
)

#: A reading the engineer rejected or the extractor abstained on leaves the
#: exactness denominator ONLY: the gold field it belongs to stays in the coverage
#: denominator, so a refused region can never raise coverage (EVAL-02, D-13).
_ABSTAIN_STATUSES = ("abstain", "abstained", "rejected", "rejected_as_reading")

#: A reading from one field/word proposal is a `label`; one table cell is a
#: `table` reading. The two are reported as separate series (EVAL-02, PDF-02).
KINDS = ("label", "table")

#: One core version, imported — the score artefact carries it, never a second
#: version constant (13-PATTERNS).
SCORE_VERSION = CORE_VERSION


#: The sample-size limit every score must report beside its ratios (EVAL-02,
#: D-10): fields on one drawing are not independent samples.
SAMPLE_LIMITS_NOTE = (
    "các trường trên cùng một bản vẽ không hoàn toàn độc lập: fields recorded on the "
    "same drawing are not fully independent, so n_fields_per_document is a "
    "sample-size limit rather than a claim of independence (EVAL-02, D-10)"
)


def score_path(run_dir) -> Path:
    """run/eval/scores.json — the CURRENT score of this run. A sidecar a re-score
    replaces: the append-only record of every pass is score_history.json."""
    return Path(run_dir) / "eval" / "scores.json"


def score_history_path(run_dir) -> Path:
    """run/eval/score_history.json — the append-only history of every scored pass
    (golden_gate.golden_state.json shape, D-13, D-14)."""
    return Path(run_dir) / "eval" / "score_history.json"


def gold_disputes_path(run_dir) -> Path:
    """run/eval/gold_disputes.json — the append-only D-16 gold-dispute tickets."""
    return Path(run_dir) / "eval" / "gold_disputes.json"


def _as_text(value) -> str:
    """One artefact value as text: None is never rendered as the reading 'None'."""
    return "" if value is None else str(value)


def _same(left, right) -> bool:
    """Exact equality of two readings: numerically exact when both are numbers
    (10.0 and 10 are the same number) and never a tolerance, so a digit error is
    still an error (EVAL-02)."""
    left, right = _as_text(left).strip(), _as_text(right).strip()
    if not left or not right:
        return left == right
    try:
        return Decimal(left) == Decimal(right)
    except InvalidOperation:
        return left.casefold() == right.casefold()


def _ratio(numerator: int, denominator: int) -> str | None:
    """A ratio as a Decimal string, or None when the denominator is 0 — `json`
    null, never 0 and never 100 percent (EVAL-02)."""
    if denominator <= 0:
        return None
    return str(Decimal(numerator) / Decimal(denominator))


def _source_key(value) -> str:
    """One source path as the key the catalogue and a proposal both use."""
    text = _as_text(value).strip()
    return str(Path(text)) if text else ""


def _reading_locator(reading: dict) -> dict:
    """The locator a reading is judged by: the `extractor_original` snapshot's when
    it recorded one, else the live reading's. A later edit never re-points the
    score at another document or page (EVAL-02, D-02)."""
    for candidate in (reading["reading"]["locator"], reading["locator"]):
        if isinstance(candidate, dict) and candidate:
            return candidate
    return {}


def _reading_source_key(reading: dict) -> str:
    """The document a reading came from, in the catalogue's source key form. ''
    when the reading records no path at all (a persisted grid cell)."""
    return _source_key(_reading_locator(reading).get("source"))


def _is_decimal(text) -> bool:
    """True when a text is a plain number — the ONLY case where a snapshot `value`
    may stand in for the reading itself (EVAL-02, CR-02)."""
    text = _as_text(text).strip()
    if not text:
        return False
    try:
        Decimal(text)
    except InvalidOperation:
        return False
    return True


def _judged_text(reading: dict, field: dict) -> str:
    """The text the number comparison judges (CR-02, D-02): the snapshot VALUE only
    when the locked answer and the snapshot value are BOTH numbers, else the
    snapshot RAW. `culvert._decimal_str` fills `value` only for numeric tokens, so a
    correct label such as C30 lives in `raw` and an empty `value` is not a number."""
    snapshot = reading["reading"]
    value = _as_text(snapshot["value"])
    if _is_decimal(field["value"]) and _is_decimal(value):
        return value
    return _as_text(snapshot["raw"])


def _locator_rect(locator) -> str:
    """The rect/cell part of a STRUCTURED locator, else '': a locator nobody
    recorded is never reported as agreed."""
    if not isinstance(locator, dict):
        return ""
    rect = locator.get("bbox") or locator.get("rect") or locator.get("cell")
    if not rect:
        return ""
    if isinstance(rect, (list, tuple)):
        return "|".join(_as_text(part) for part in rect)
    return _as_text(rect)


def _locator_text(locator) -> str:
    """One locator as report text (D-12): a structured locator is rendered, the
    engineer's own locator string is kept verbatim."""
    if isinstance(locator, dict):
        parts = []
        if locator.get("page") is not None:
            parts.append(f"page {_as_text(locator.get('page'))}")
        rect = _locator_rect(locator)
        if rect:
            parts.append(f"rect {rect}")
        return " ".join(parts)
    return _as_text(locator).strip()


def _scored_reading(record: dict) -> dict:
    """The reading the scorer judges: the `extractor_original` snapshot taken
    BEFORE any human edit. The live `raw`/`value` beside it is never scored, which
    is what makes "before any human edit" a fact rather than a convention
    (EVAL-02, D-02, T-13-03).

    A record with no snapshot (a persisted vector grid cell) is its own recorded
    reading: nothing has rewritten it."""
    snapshot = record.get("extractor_original")
    if isinstance(snapshot, dict):
        return {
            "raw": _as_text(snapshot.get("raw")),
            "value": _as_text(snapshot.get("value")),
            "locator": snapshot.get("locator"),
        }
    return {
        "raw": _as_text(record.get("raw")),
        "value": _as_text(record.get("value")),
        "locator": record.get("locator"),
    }


def _reading(record: dict, kind: str, evidence_id, locator=None) -> dict:
    """One persisted record as a scoring input: BOTH views are kept — the live
    `raw` for the manual-entry fact and the snapshot for the score."""
    return {
        "evidence_id": str(evidence_id),
        "kind": kind,
        "raw": _as_text(record.get("raw")),
        "value": _as_text(record.get("value")),
        "unit": _as_text(record.get("unit")),
        "component": _as_text(record.get("component")),
        "row": record.get("row"),
        "col": record.get("col"),
        "region_id": _as_text(record.get("region_id") or record.get("grid_id")),
        "locator": record.get("locator") or locator or {},
        "status": _as_text(record.get("status")),
        "image": _as_text(record.get("preview_png")),
        "reading": _scored_reading(record),
    }


def _holdout_sources(catalog: dict) -> set[str]:
    """The designated hold-out source keys of the locked catalogue: the engineer's
    `sources` MINUS every development-role path. KM122 was used to tune the
    extractor, so a reading taken from it is never this run's independent sample
    (EVAL-02, D-01, CR-01, T-13-08-03)."""
    return {
        _source_key(record.get("path"))
        for record in catalog.get("sources") or []
        if _as_text(record.get("role")) != "development"
    }


def _reading_is_holdout(reading: dict, holdout: set[str]) -> bool:
    """Only a reading ATTRIBUTABLE to a designated hold-out source is scored
    (EVAL-02, D-01, CR-01): a locator naming a path outside the hold-out set is
    ANOTHER document's evidence and never this run's measurement, and a reading
    that still records no path after the grid inherit (`_grid_readings`) is
    unattributable — it is OMITTED, never kept as a hold-out extra."""
    source = _reading_source_key(reading)
    return bool(source) and source in holdout


def _field_readings(run_dir: Path) -> list[dict]:
    """Every persisted FIELD proposal, read through `culvert.load_proposal` — the
    scorer adds no second extractor and reads no document (EVAL-02)."""
    from kcs_core import culvert  # lazy: the eval<->culvert import cycle

    base = Path(run_dir) / "culvert" / "proposals"
    if not base.is_dir():
        return []
    out: list[dict] = []
    for path in sorted(base.glob("*.json")):
        record = culvert.load_proposal(Path(run_dir), path.stem)
        out.append(_reading(record, "label", record.get("evidence_id") or path.stem))
    return out


def _inherited_locator(locator, grid: dict) -> dict:
    """One cell locator with the GRID's source and page copied onto it where the
    cell records none (EVAL-02, CR-01): `culvert.propose_grid` persists
    `{space, page, bbox}` on the cell and the source on the grid record, so a grid
    cell is unattributable without this read-time inherit. The stored grid JSON is
    never rewritten — nothing here re-points a cell at another document, it only
    makes the grid's own identity visible to `_reading_is_holdout`."""
    out = dict(locator) if isinstance(locator, dict) else {}
    if not _as_text(out.get("source")).strip() and grid.get("source"):
        out["source"] = grid["source"]
    if not _as_text(out.get("page")).strip() and grid.get("page") is not None:
        out["page"] = grid.get("page")
    return out


def _grid_readings(run_dir: Path) -> list[dict]:
    """Every persisted GRID cell as a `table` reading, read through
    `culvert.load_grid` and scored on the grid's `extractor_original` cell
    snapshot when it carries one (the OCR grid path), else on the cell itself
    (EVAL-02, PDF-02). The grid's source and page are inherited onto both the cell
    locator and the snapshot locator through `_inherited_locator`."""
    from kcs_core import culvert

    base = Path(run_dir) / "culvert" / "grids"
    if not base.is_dir():
        return []
    out: list[dict] = []
    for path in sorted(base.glob("*.json")):
        grid = culvert.load_grid(Path(run_dir), path.stem)
        snapshot = {
            _as_text(cell.get("id")): cell
            for cell in ((grid.get("extractor_original") or {}).get("cells") or [])
        }
        grid_id = _as_text(grid.get("grid_id") or path.stem)
        for cell in grid.get("cells") or []:
            cell_id = _as_text(cell.get("id"))
            record = dict(cell)
            record["locator"] = _inherited_locator(cell.get("locator"), grid)
            record["region_id"] = grid_id
            record["preview_png"] = grid.get("preview_png")
            if cell_id in snapshot:
                original = dict(snapshot[cell_id])
                original["locator"] = _inherited_locator(original.get("locator"), grid)
                record["extractor_original"] = original
            out.append(_reading(record, "table", f"{grid_id}:{cell_id}"))
    return out


def _critical_fields(run_dir, catalog) -> list[dict]:
    """Every locked ELIGIBLE critical field: the catalogue's scored regions/fields
    joined with the engineer's ingested answers.

    The denominator is the engineer-confirmed field set — never the list of fields
    the extractor happened to read — and a field with no answer at all is still
    critical and still counted, so a hard or rejected region is never dropped
    after a bad score (EVAL-02, D-02, D-13)."""
    answers = {
        _as_text(field.get("field_id")): field
        for field in (_load_json(gold_path(run_dir)) or {}).get("fields") or []
    }
    fields: list[dict] = []
    seen: set[str] = set()
    for region in catalog.get("regions") or []:
        group = _as_text(region.get("group"))
        for field in region.get("fields") or []:
            if not field.get("scored", True):
                continue
            field_id = _as_text(field.get("field_id"))
            if not field_id or field_id in seen:
                continue
            seen.add(field_id)
            answer = answers.get(field_id) or {}
            locator = answer.get("locator")
            fields.append(
                {
                    "field_id": field_id,
                    "source": _as_text(
                        field.get("source") or answer.get("source") or region.get("source")
                    ),
                    "region": _as_text(field.get("region") or region.get("region_id")),
                    "page": _as_text(field.get("page") or answer.get("page")),
                    "group": _as_text(field.get("group") or group or region.get("group")),
                    "kind": _as_text(region.get("kind") or "label"),
                    "value": _as_text(answer.get("value")),
                    "unit": _as_text(answer.get("unit")),
                    "component": _as_text(answer.get("component")),
                    "locator": _as_text(locator),
                    "rect": _locator_rect(locator),
                    "row": field.get("row", answer.get("row")),
                    "col": field.get("col", answer.get("col")),
                    "answered": bool(_as_text(answer.get("value"))),
                }
            )
    for field_id, answer in answers.items():
        if not field_id or field_id in seen:
            continue
        seen.add(field_id)
        fields.append(
            {
                "field_id": field_id,
                "source": _as_text(answer.get("source")),
                "region": _as_text(answer.get("region")),
                "page": _as_text(answer.get("page")),
                "group": "",
                "kind": "label",
                "value": _as_text(answer.get("value")),
                "unit": _as_text(answer.get("unit")),
                "component": _as_text(answer.get("component")),
                "locator": _as_text(answer.get("locator")),
                "rect": _locator_rect(answer.get("locator")),
                "row": answer.get("row"),
                "col": answer.get("col"),
                "answered": bool(_as_text(answer.get("value"))),
            }
        )
    return fields


def _group_maps(catalog: dict) -> tuple[dict, dict, dict]:
    """field_id / source path / region id -> the group the LOCKED catalogue gave
    it (EVAL-02): group membership is the engineer's designation, never inferred
    from what the extractor read."""
    by_field: dict[str, str] = {}
    by_source: dict[str, str] = {}
    by_region: dict[str, str] = {}
    for source in catalog.get("sources") or []:
        group = _as_text(source.get("group"))
        if group in GROUPS:
            by_source[_source_key(source.get("path"))] = group
    for region in catalog.get("regions") or []:
        group = _as_text(region.get("group"))
        if group not in GROUPS:
            continue
        if region.get("region_id"):
            by_region[_as_text(region["region_id"])] = group
        if region.get("source"):
            by_source.setdefault(_source_key(region.get("source")), group)
        for field in region.get("fields") or []:
            if field.get("field_id"):
                by_field[_as_text(field["field_id"])] = group
    return by_field, by_source, by_region


def _group_of(reading: dict, by_field, by_source, by_region) -> str:
    """The group a reading belongs to: the catalogue's own assignment first, then
    the source it was read from. A table read out of an embedded image is `scan`
    even when the file also carries vector text (EVAL-02, PDF-02)."""
    for candidate in (reading["evidence_id"], reading["region_id"]):
        candidate = _as_text(candidate)
        group = by_field.get(candidate) or by_region.get(candidate)
        if group:
            return group
    locator = reading["locator"]
    source = locator.get("source") if isinstance(locator, dict) else ""
    group = by_source.get(_source_key(source))
    if group:
        return group
    return "scan" if reading["kind"] == "table" else "vector"


def _field_group(field: dict, by_field, by_source, by_region) -> str:
    """The group one gold field is scored in — the same lookup as a reading, so
    the coverage denominator and its numerator can never come from two different
    populations."""
    group = _as_text(field.get("group"))
    if group in GROUPS:
        return group
    for candidate in (field["field_id"], field["region"]):
        group = by_field.get(candidate) or by_region.get(candidate)
        if group:
            return group
    group = by_source.get(_source_key(field["source"]))
    return group if group in GROUPS else "vector"


def _candidate_ids(reading: dict) -> list[str]:
    """The ids one reading may identify a gold field by: its evidence id and, for
    a grid cell (`grid:cell`), the cell id the sheet names."""
    ids = [reading["evidence_id"]]
    if ":" in reading["evidence_id"]:
        ids.append(reading["evidence_id"].split(":")[-1])
    return [i for i in ids if i]


def _match_gold(reading: dict, fields: list[dict]) -> dict | None:
    """The ONE gold field this reading identifies, or None (D-13): field id
    equality first, then an identical STRUCTURED locator, then the source+page the
    reading was taken from — the identity the designate → extract path actually
    has (`f-N` gold beside a `{sha[:8]}-p{page}-{n}` proposal, CR-01). There is no
    fuzzy match: an unidentified reading is an extra, never a silent hit."""
    ids = _candidate_ids(reading)
    for field in fields:
        if field["field_id"] in ids:
            return field
    locator = _reading_locator(reading)
    rect = _locator_rect(locator)
    page = locator.get("page")
    if rect:
        for field in fields:
            if field["rect"] and field["rect"] == rect and field["page"] == _as_text(page):
                return field
    return _match_by_source_page(reading, locator, fields)


def _match_by_source_page(reading: dict, locator: dict, fields: list[dict]) -> dict | None:
    """The gold field a reading shares its source with (CR-01), or None.

    Designate-seeded gold carries NO page — `_seed_region` never opened the
    document — so a BLANK gold page means THIS source and matches a reading taken
    from any page of it (this-source). A gold page that IS set still has to equal
    the reading's page, which also leaves a page-less reading unmatched. When
    several gold fields remain the reading's REGION decides, and a tie that is
    still unresolved is no match: the reading stays an extra and the gold field
    stays uncovered rather than being paired by guess (D-13)."""
    source = _source_key(locator.get("source"))
    if not source:
        return None
    page = _as_text(locator.get("page")).strip()
    candidates = [
        field
        for field in fields
        if _source_key(field["source"]) == source
        and (not _as_text(field["page"]).strip() or _as_text(field["page"]).strip() == page)
    ]
    if len(candidates) == 1:
        return candidates[0]
    region = _as_text(reading["region_id"]).strip()
    narrowed = [
        field for field in candidates if region and _as_text(field["region"]).strip() == region
    ]
    return narrowed[0] if len(narrowed) == 1 else None


def _mismatch_class(reading: dict, field: dict) -> str | None:
    """The ONE D-11 class of a matched reading: unit, component, row/column, then
    the number itself, then the locator when both sides record one. Exact numeric
    equality only — no tolerance ever hides a digit error (EVAL-02). The number leg
    judges `_judged_text`: the snapshot value for numbers, the snapshot raw for a
    label (CR-02)."""
    if field["unit"] and reading["unit"] and not _same(field["unit"], reading["unit"]):
        return "unit"
    if (
        field["component"]
        and reading["component"]
        and not _same(field["component"], reading["component"])
    ):
        return "component"
    if (
        reading["kind"] == "table"
        and field.get("row") is not None
        and reading["row"] is not None
        and (not _same(field["row"], reading["row"]) or not _same(field.get("col"), reading["col"]))
    ):
        return "row_col"
    if not _same(field["value"], _judged_text(reading, field)):
        return "number"
    rect = _locator_rect(reading["locator"])
    if field["rect"] and rect and field["rect"] != rect:
        return "locator"
    return None


def _record_of(reading: dict, field: dict | None, error_class: str | None) -> dict:
    """One scored record. `reading` IS the snapshot raw — the live view is kept
    beside it for the manual fact and is never the score (EVAL-02, D-02)."""
    snapshot = reading["reading"]
    manual = _as_text(reading["raw"]) != _as_text(snapshot["raw"])
    abstain = reading["status"] in _ABSTAIN_STATUSES
    return {
        "evidence_id": reading["evidence_id"],
        "field_id": field["field_id"] if field else None,
        "kind": reading["kind"],
        "raw": reading["raw"],
        "value": reading["value"],
        "reading": snapshot["raw"],
        "extractor_original": {
            "raw": snapshot["raw"],
            "value": snapshot["value"],
            "locator": snapshot["locator"],
        },
        "locator": reading["locator"],
        "locator_extractor": snapshot["locator"],
        "manual": manual,
        "abstain": abstain,
        "exact": field is not None and error_class is None and not manual and not abstain,
        "error_class": error_class,
    }


def _error_row(reading: dict, field: dict | None, error_class: str) -> dict:
    """One D-11/D-12 error row: file/page/region, the class, and the gold ↔
    extractor-original ↔ locator triple a reader needs to check it, with the
    local image link when one was recorded."""
    locator = reading["locator"] if isinstance(reading["locator"], dict) else {}
    return {
        "file": _as_text((field or {}).get("source") or locator.get("source")),
        "page": _as_text((field or {}).get("page") or locator.get("page")),
        "region": _as_text((field or {}).get("region") or reading["region_id"]),
        "error_class": error_class,
        "gold": _as_text((field or {}).get("value")),
        "extractor_original": _as_text(reading["reading"]["raw"]),
        "locator_gold": _as_text((field or {}).get("locator")),
        "locator_extractor": _locator_text(reading["reading"]["locator"]),
        "image": reading["image"],
    }


def _measure(group: str, records: list[dict], n_gold: int) -> dict:
    """The three ratios of one slice: exactness = correct critical NON-ABSTAIN
    readings over non-abstain readings, coverage = gold critical fields with a
    matching reading over ALL locked eligible critical fields, gt_correct = correct
    over all gold critical fields. A zero denominator is `cannot_score` with
    JSON-null ratios, and the slice passes only when BOTH thresholds are reached
    (EVAL-02, D-13)."""
    scored = [record for record in records if not record["abstain"]]
    correct = [record for record in scored if record["exact"]]
    covered = {
        record["field_id"] for record in records if record["field_id"] and not record["abstain"]
    }
    exactness = _ratio(len(correct), len(scored))
    coverage = _ratio(len(covered), n_gold)
    thresholds = THRESHOLDS[group]
    if exactness is None or coverage is None:
        status = "cannot_score"
    elif Decimal(exactness) >= Decimal(thresholds["exactness"]) and Decimal(coverage) >= Decimal(
        thresholds["coverage"]
    ):
        status = "measured_pass"
    else:
        status = "below_threshold"
    return {
        "status": status,
        "exactness": exactness,
        "coverage": coverage,
        "gt_correct": _ratio(
            len({record["field_id"] for record in correct if record["field_id"]}), n_gold
        ),
    }


def _series(group: str, records: list[dict], n_gold: int) -> dict:
    """One label/table series inside a group: scored with the group's thresholds
    and reported SEPARATELY — a clean label series never lifts a table series, and
    the group's pass/fail never reads these (PDF-02, EVAL-02)."""
    return {**_measure(group, records, n_gold), "n_records": len(records)}


def _dominant_kind(group: str, records: list[dict]) -> str:
    """The kind most of a group's readings are; an empty group falls back to the
    nature of its designation (a scan group reads tables, a vector group words)."""
    kinds = [record["kind"] for record in records]
    if not kinds:
        return "table" if group == "scan" else "label"
    return "table" if kinds.count("table") * 2 > len(kinds) else "label"


def _group_payload(group: str, records: list[dict], gold_fields: list[dict]) -> dict:
    """One group's score: the three ratios, the accompanying label/table series and
    the records they were computed from. `denominator` is the mẫu số the contract
    spells as a Decimal string ("0" is cannot_score, never a hundred) and
    `coverage_denominator` is the same count as an integer (EVAL-02, D-13)."""
    n_gold = len(gold_fields)
    manual = [record for record in records if record["manual"]]
    payload = {
        "kind": _dominant_kind(group, records),
        **_measure(group, records, n_gold),
        "manual_rate": str(Decimal(len(manual))),
        "denominator": str(Decimal(n_gold)),
        "coverage_denominator": n_gold,
        "exactness_denominator": str(
            Decimal(len([record for record in records if not record["abstain"]]))
        ),
        "n_gold": n_gold,
        "n_records": len(records),
        "records": records,
    }
    for kind in KINDS:
        payload[kind] = _series(
            group, [record for record in records if record["kind"] == kind], n_gold
        )
    return payload


def _sample_limits(fields: list[dict], catalog: dict) -> dict:
    """The sample-size limits reported beside every score (EVAL-02, D-10): how many
    documents and critical fields were scored, split per document, with the flat
    statement that fields on one drawing are not independent samples."""
    per_document: dict[str, int] = {}
    for field in fields:
        key = _source_key(field["source"]) or "-"
        per_document[key] = per_document.get(key, 0) + 1
    return {
        "n_documents": len(catalog.get("sources") or []),
        "n_fields": len(fields),
        "n_fields_per_document": per_document,
        "note": SAMPLE_LIMITS_NOTE,
    }


def score(run_dir) -> dict:
    """Score the locked hold-out against the extractor's ORIGINAL readings (EVAL-02,
    D-13, D-16).

    Preconditions, each of them a refusal rather than a zero: the catalogue must be
    `locked` (a `preparing` / `accuracy_not_demonstrated` catalogue is never
    scored). Every reading is judged on its `extractor_original` snapshot, so an
    edit after the snapshot changes the manual fact and never the score. Matching is
    one-to-one: an extra or duplicate reading is an error class and never raises
    coverage, and a rejected region's gold field stays in the coverage denominator.

    The payload carries the per-group ratios (Decimal strings, never quantized), the
    closed-class error rows, the manual count and the score artefact is written to
    run/eval/scores.json. Nothing is approved here and no label is ever flipped."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    catalog = load_catalog(run_dir)
    status = _as_text(catalog.get("status"))
    if status != "locked":
        raise EvalError(
            [
                f"the scoring catalogue is {status or 'absent'}: only a locked "
                "hold-out with a locked gold set is scored — preparing and "
                "accuracy_not_demonstrated are never scored (EVAL-01, D-01)"
            ]
        )

    fields = _critical_fields(run_dir, catalog)
    by_field, by_source, by_region = _group_maps(catalog)
    holdout = _holdout_sources(catalog)
    readings = [
        reading
        for reading in _field_readings(run_dir) + _grid_readings(run_dir)
        if _reading_is_holdout(reading, holdout)
    ]

    records_by_group: dict[str, list] = {group: [] for group in GROUPS}
    gold_by_group: dict[str, list] = {group: [] for group in GROUPS}
    for field in fields:
        gold_by_group[_field_group(field, by_field, by_source, by_region)].append(field)

    matched: set[str] = set()
    errors: list[dict] = []
    for reading in readings:
        group = _group_of(reading, by_field, by_source, by_region)
        field = _match_gold(reading, fields)
        if field is None:
            error_class = "extra_proposal"
        elif field["field_id"] in matched:
            error_class = "duplicate_proposal"
        else:
            matched.add(field["field_id"])
            error_class = (
                None if reading["status"] in _ABSTAIN_STATUSES else _mismatch_class(reading, field)
            )
        records_by_group[group].append(_record_of(reading, field, error_class))
        if error_class:
            errors.append(_error_row(reading, field, error_class))

    groups = {
        group: _group_payload(group, records_by_group[group], gold_by_group[group])
        for group in GROUPS
    }
    # Only a group the locked gold actually covers votes on the overall status: a
    # gold-empty pile of extras is reported, never a denominator (EVAL-02, D-13,
    # CR-01), while a group WITH gold and no reading still scores as coverage 0.
    scored_groups = [group for group in GROUPS if gold_by_group[group]]
    if not scored_groups or any(
        groups[group]["status"] == "cannot_score" for group in scored_groups
    ):
        overall = "cannot_score"
    elif all(groups[group]["status"] == "measured_pass" for group in scored_groups):
        overall = "measured_pass"
    else:
        overall = "below_threshold"

    manual = sum(
        1 for records in records_by_group.values() for record in records if record["manual"]
    )
    n_records = sum(len(records) for records in records_by_group.values())
    payload = {
        "score_version": SCORE_VERSION,
        "catalog_version": catalog.get("version"),
        "status": overall,
        "manual_rate": str(Decimal(manual)),
        "manual_share": _ratio(manual, n_records) or "0",
        "sample_limits": _sample_limits(fields, catalog),
        "thresholds": {group: dict(THRESHOLDS[group]) for group in GROUPS},
        "groups": groups,
        "errors": errors,
        "generated_at": datetime.now().astimezone().isoformat(),
    }
    _write_json_atomic(require_run_artifact(run_dir, score_path(run_dir)), payload)
    return payload


def append_score_history(run_dir, scores) -> Path:
    """Append one row for this scored pass to run/eval/score_history.json
    (golden_gate._append_state shape, D-13, D-14).

    Rows are NEVER erased and a re-score is always a NEW row: a slice that failed
    stays failed in the history even after a later pass, and nothing here can
    relabel it (D-13)."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    path = require_run_artifact(run_dir, score_history_path(run_dir))
    state = _load_json(path) or {"rows": []}
    rows = state.setdefault("rows", [])
    rows.append(
        {
            "at": datetime.now().astimezone().isoformat(),
            "catalog_version": scores.get("catalog_version"),
            "score_version": scores.get("score_version"),
            "status": scores.get("status"),
            "manual_rate": scores.get("manual_rate"),
            "groups": {
                group: record.get("status")
                for group, record in (scores.get("groups") or {}).items()
            },
            "sample_limits": scores.get("sample_limits"),
        }
    )
    return _write_json_atomic(path, state)


def load_gold_disputes(run_dir) -> list[dict]:
    """The D-16 gold-dispute tickets recorded so far ([] when never written)."""
    return list((_load_json(gold_disputes_path(Path(run_dir))) or {}).get("rows") or [])


def append_gold_dispute(run_dir, field_id, reason) -> Path:
    """Append one D-16 gold-dispute ticket: a suspected wrong answer is collected
    for a SEPARATE human pass over the source, and the ticket NEVER edits
    run/eval/gold.json and never re-scores by itself — the locked answers and the
    pass's score stay exactly as they were (D-16)."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    path = require_run_artifact(run_dir, gold_disputes_path(run_dir))
    state = _load_json(path) or {"rows": []}
    state.setdefault("rows", []).append(
        {
            "field_id": str(field_id),
            "reason": str(reason),
            "at": datetime.now().astimezone().isoformat(),
            "score_version": SCORE_VERSION,
        }
    )
    return _write_json_atomic(path, state)


# ---------------------------------------------------------------------------
# EVAL-03: the release gate, through the checks this project already has
# ---------------------------------------------------------------------------


def _release_token_current(run_dir: Path, payload: dict) -> bool:
    """True when an approved `culvert_release` row still hashes THIS payload
    (D-15 step 2).

    The same lookup `culvert_output.release_token_current` makes, kept beside the
    predicate so all three EVAL-03 legs are readable in ONE function; the strict
    direction is safe because it can only make EVAL-03 more conservative than the
    gate, never greener."""
    from kcs_core.profile import token_valid

    return any(
        isinstance(row, dict)
        and row.get("gate") == "culvert_release"
        and token_valid(row, payload)
        for row in _load_json(Path(run_dir) / "approvals.json") or []
    )


def unresolved_critical(run_dir, export_id) -> dict:
    """The EVAL-03 predicate: is every critical item resolved, by the gates this
    project ALREADY has? (EVAL-03, D-10, D-15.)

    Three legs, each an existing check — there is no second verification path:

    1. `culvert_reconcile.verify_reference` must return a CLOSED set without
       raising: a set whose pinned row this run no longer displays raises and is
       never a pass, and a set that is not closed stays `preparing`.
    2. `culvert_output.official_blockers` must be EMPTY: the whole staged set
       holds every D-14 condition.
    3. the step-2 `culvert_release` decision must still hash the staged set's
       exact file hashes.

    A missing export id is `not_measured`: there is no set to verify, and an
    agreement of totals alone is never authority (D-16). `ok` is true ONLY when
    all three hold; nothing here writes a run artefact and no number is
    recomputed."""
    from kcs_core import culvert_output, culvert_reconcile

    run_dir = Path(run_dir)
    export_id = _as_text(export_id).strip() or None
    if export_id is None:
        return {
            "ok": False,
            "status": "not_measured",
            "export_id": None,
            "blockers": [
                "no released export set: EVAL-03 has no staged set to verify, so "
                "it is not measured (D-15, D-10)"
            ],
            "evidence": "no culvert_release decision names an export id",
        }
    try:
        reference = culvert_reconcile.verify_reference(run_dir)
    except culvert_reconcile.ReconcileError as e:
        return {
            "ok": False,
            "status": "preparing",
            "export_id": export_id,
            "blockers": list(e.errors),
            "evidence": (
                "run/culvert/reference.json: the closed reference set no longer "
                f"matches this run ({len(e.errors)} divergence(s))"
            ),
        }
    if reference.get("status") != "closed":
        return {
            "ok": False,
            "status": "preparing",
            "export_id": export_id,
            "blockers": list(reference.get("blockers") or [])
            or ["the culvert reference set is not closed (D-13)"],
            "evidence": (
                f"run/culvert/reference.json status {reference.get('status')} for "
                f"export {export_id}"
            ),
        }
    blockers = culvert_output.official_blockers(run_dir, export_id)
    if blockers:
        return {
            "ok": False,
            "status": "preparing",
            "export_id": export_id,
            "blockers": blockers,
            "evidence": (
                f"reference set closed ({len(reference.get('rows') or [])} pinned "
                f"row(s)); export {export_id} is not releasable yet"
            ),
        }
    payload = culvert_output.release_payload(
        export_id, culvert_output.export_manifest(run_dir, export_id)
    )
    if not _release_token_current(run_dir, payload):
        return {
            "ok": False,
            "status": "preparing",
            "export_id": export_id,
            "blockers": [
                f"no approved culvert_release decision over the staged hashes of "
                f"{export_id}: step 2 of D-15 does not cover these bytes"
            ],
            "evidence": f"export {export_id} holds every D-14 condition, un-released",
        }
    return {
        "ok": True,
        "status": "measured_pass",
        "export_id": export_id,
        "blockers": [],
        "evidence": (
            f"reference set closed and verified ({reference.get('verified', 0)} "
            f"row(s)); export {export_id} holds every D-14 condition and its "
            "culvert_release decision still hashes those files"
        ),
    }


# ---------------------------------------------------------------------------
# AGY-02 / RUN-02: the host's own log and the step parity table
# ---------------------------------------------------------------------------

#: The pinned label for a host-log extract (AGY-02, D-07): an AGY conversation
#: payload is a protobuf blob, so the rows come from a PRINTABLE-STRING scan and
#: the artefact says so rather than pretending to a schema the host never
#: promised.
HOST_LOG_KIND = "printable_string_not_schema_stable"


def host_log_path(run_dir) -> Path:
    """run/eval/host_log.json — the recorded extract of the host's own calls."""
    return Path(run_dir) / "eval" / "host_log.json"


def parity_path(run_dir) -> Path:
    """run/eval/parity.json — the D-08 step parity table op_eval_parity persisted,
    and the artefact the D-10 RUN-02 cell is derived from (WR-01)."""
    return Path(run_dir) / "eval" / "parity.json"


def steps_path(run_dir, driver: str) -> Path:
    """run/eval/{driver}_steps.json — one driver's recorded step list (D-08)."""
    return Path(run_dir) / "eval" / f"{driver}_steps.json"


def _balanced_end(text: str, start: int) -> int | None:
    """The index of the `}` that closes the `{` at `start`, or None when the run
    is unbalanced (a truncated payload)."""
    depth = 0
    for index in range(start, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    return None


def _json_objects(text: str) -> list[dict]:
    """Every balanced `{...}` run that parses as a JSON object, in text order.

    The printable payload carries its JSON fragments unlabelled and unwrapped, so
    they are found by scanning rather than read from a column (D-07). Nested
    objects are skipped: the outermost run is consumed as one object."""
    objects: list[dict] = []
    start = text.find("{")
    while start >= 0:
        end = _balanced_end(text, start)
        if end is None:
            return objects
        try:
            parsed = json.loads(text[start : end + 1])
        except ValueError:
            parsed = None
        if isinstance(parsed, dict):
            objects.append(parsed)
            start = text.find("{", end + 1)
        else:
            start = text.find("{", start + 1)
    return objects


def _first_status_object(objects: list[dict], start: int) -> dict | None:
    """The FIRST printable object at or after `start` that carries a `status` key,
    or None (D-15, apply-scan).

    The AGY payload re-encodes `Arguments` as its own object between the call and
    the returned envelope, so the object adjacent to the call is usually NOT the
    envelope (13-07 `AGY-vector.md` §2a). The scan takes the first status dict
    only — it never walks past one status object to a later one — so a step's own
    envelope can never be displaced by a neighbouring step's."""
    for candidate in objects[start:]:
        if "status" in candidate:
            return candidate
    return None


def extract_host_log(host_db, out_path) -> Path:
    """Extract the host's OWN record of the MCP calls it made (AGY-02, D-07).

    The conversation store is opened READ-ONLY (a `sqlite3` URI in `mode=ro`,
    T-13-01): this function never INSERTs, UPDATEs or DELETEs, and the database
    bytes are unchanged by the call. Every `steps.step_payload` is a protobuf
    blob, so the `call_mcp_tool` rows are pulled out by a printable-string scan of
    the JSON objects beside that marker — the artefact records
    `printable_string_not_schema_stable`, because that is what it is.

    A row is `{idx, tool, arguments, envelope}`: the tool the host called, the
    arguments it passed and the envelope it got back. The envelope is the first
    printable object of that same step carrying a `status` key, at or after the
    call object (D-15, apply-scan): the adjacent object is where a real payload
    re-encodes `Arguments`, so an adjacent-only lookup left every real row with a
    `null` envelope. The result is written as a NEW JSON artefact at `out_path`,
    hashed by `db_sha256` so the extract points at the exact database bytes it
    read. Copying a live store into the run is the caller's job (13-07); this
    function only reads the file it is given."""
    import sqlite3

    from kcs_core.dossier import _write_json_atomic

    db = Path(host_db)
    rows: list[dict] = []
    try:
        conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    except sqlite3.Error as e:
        raise EvalError(
            [f"cannot open the AGY conversation store read-only: {db} ({e})"]
        ) from e
    try:
        for idx, payload in conn.execute(
            "SELECT idx, step_payload FROM steps ORDER BY idx"
        ):
            text = bytes(payload or b"").decode("utf-8", "replace")
            if "call_mcp_tool" not in text:
                continue
            objects = _json_objects(text)
            for position, obj in enumerate(objects):
                tool = _as_text(obj.get("tool") or obj.get("ToolName")).strip()
                if not tool:
                    continue
                envelope = obj.get("envelope")
                if envelope is None:
                    envelope = _first_status_object(objects, position + 1)
                rows.append(
                    {
                        "idx": int(idx),
                        "tool": tool,
                        "arguments": obj.get("arguments") or obj.get("Arguments"),
                        "envelope": envelope,
                    }
                )
    except sqlite3.Error as e:
        raise EvalError(
            [f"cannot read the AGY conversation store: {db} ({e})"]
        ) from e
    finally:
        conn.close()
    return _write_json_atomic(
        Path(out_path),
        {
            "extraction_kind": HOST_LOG_KIND,
            "db_sha256": sha256_file(db),
            "rows": rows,
        },
    )


#: The transport keys a driver may name for ITSELF: metadata about how a step
#: ran, never business data. Frozen here rather than imported from the test
#: helper (`src` never imports `tests`), and ONLY these are ever excluded — a
#: value, error or checkpoint difference is never dropped to make two drivers
#: look equal (RUN-02, D-08, D-12).
PARITY_TRANSPORT_KEYS = frozenset(
    {"driver", "timestamp", "created_at", "generated_at", "at"}
)

#: The envelope keys one parity step compares (D-08).
PARITY_ENVELOPE_KEYS = ("status", "data", "errors", "checkpoints")


def _parity_payload(obj):
    """`normalize_payload` semantics for production: the transport keys are
    dropped everywhere, every other value is kept EXACTLY as it is."""
    if isinstance(obj, dict):
        return {
            key: _parity_payload(value)
            for key, value in obj.items()
            if key not in PARITY_TRANSPORT_KEYS
        }
    if isinstance(obj, list):
        return [_parity_payload(value) for value in obj]
    return obj


def _parity_step(entry: dict, position: int) -> tuple:
    """One recorded step as (step, name, compared envelope keys)."""
    envelope = _parity_payload(entry.get("envelope") or {})
    return (
        entry.get("step") if entry.get("step") is not None else position + 1,
        _as_text(entry.get("name")),
        {key: envelope.get(key) for key in PARITY_ENVELOPE_KEYS},
    )


def parity_table(left, right) -> dict:
    """Compare two drivers step by step and name the FIRST diverging step
    (RUN-02, D-08).

    Each side is a recorded step list (`run/eval/cli_steps.json` /
    `run/eval/mcp_steps.json`), one entry per command the engineer ran:
    `{step, name, envelope}`. After the normalize_payload exclusions — the
    transport keys and nothing else — the two sides must agree on the name and on
    status/data/errors/checkpoints; the FIRST step that does not is
    `diverging_step`, whatever the totals say. Two empty lists agree: a run with
    nothing to compare is not a divergence."""
    left = list(left or [])
    right = list(right or [])
    steps: list[dict] = []
    diverging: str | None = None
    for position in range(max(len(left), len(right))):
        left_step = _parity_step(left[position], position) if position < len(left) else None
        right_step = (
            _parity_step(right[position], position) if position < len(right) else None
        )
        step, name, _ = left_step or right_step
        if left_step is None or right_step is None:
            differences = ["missing_step"]
        else:
            differences = [
                key
                for key in PARITY_ENVELOPE_KEYS
                if left_step[2][key] != right_step[2][key]
            ]
            if left_step[1] != right_step[1]:
                differences.insert(0, "name")
        match = not differences
        if not match and diverging is None:
            diverging = name
        steps.append(
            {"step": step, "name": name, "match": match, "differences": differences}
        )
    return {
        "diverging_step": diverging,
        "match": diverging is None,
        "n_steps": len(steps),
        "steps": steps,
    }


def write_parity_table(run_dir, table) -> Path:
    """Persist a computed D-08 parity table to `run/eval/parity.json` (WR-01,
    RUN-02).

    This is the artefact the D-10 RUN-02 cell is derived from, so it is written
    from the table that was just compared — never reconstructed from a report —
    and `match`, `diverging_step`, `n_steps` and every step row are stored exactly
    as the comparison produced them. Persisting a table is not a measurement of
    anything by itself: it records what the two drivers did."""
    from kcs_core.dossier import _write_json_atomic

    run_dir = Path(run_dir)
    return _write_json_atomic(require_run_artifact(run_dir, parity_path(run_dir)), table)


# ---------------------------------------------------------------------------
# the acceptance report (D-09, D-10, D-11, D-12)
# ---------------------------------------------------------------------------


def regions_dir(run_dir) -> Path:
    """run/eval/regions — every region clip of this run (D-12)."""
    return Path(run_dir) / "eval" / "regions"


def region_image_path(run_dir, field_id) -> Path:
    """The ONE region image path of a gold field (`{field_id}.png`), never a
    second guess at which clip belongs to which row."""
    return regions_dir(run_dir) / f"{slugify(_as_text(field_id))}.png"


def _rect_numbers(value):
    """Four numbers out of a structured locator (`bbox`/`rect`/`cell`) or a
    `rect` text ('a|b|c|d'), or None when the field records no usable rect: a
    clip is never rendered from a rectangle nobody recorded (D-12)."""
    if isinstance(value, dict):
        value = value.get("bbox") or value.get("rect") or value.get("cell")
    if isinstance(value, (list, tuple)):
        parts = list(value)[:4]
    elif isinstance(value, str):
        parts = re.split(r"[|,\s]+", value.strip())
    else:
        return None
    try:
        numbers = [float(part) for part in parts]
    except (TypeError, ValueError):
        return None
    return tuple(numbers) if len(numbers) == 4 else None


def _page_number(field: dict) -> int:
    """The 1-based page a field's rect lives on: the field's own page, else the
    structured locator's. A field that records no page is clipped from the first
    page of the source it names — the rect, not the page number, is what pins the
    region."""
    locator = field.get("locator")
    for candidate in (
        field.get("page"),
        locator.get("page") if isinstance(locator, dict) else None,
    ):
        text = _as_text(candidate).strip()
        if text.isdigit():
            return int(text)
    return 1


def write_region_image(run_dir, field) -> dict:
    """Render ONE gold field's region as a NEW PNG under the run (D-12, T-13-02).

    The field's source is opened through `require_recorded_source`, which
    re-hashes the run's recorded sources FIRST: a clip is only ever rendered from
    a recorded source whose bytes still match, and an unrecorded file can never
    become report evidence. The rect comes from the field's structured locator
    (or its `rect` text) and the image is written with the pymupdf pixmap already
    in the stack — no new imaging dependency, no embedded picture.

    The target is a new file under `run/eval/regions` (an existing one is refused,
    D-16) and the source document itself is never written (T-13-02). Returns the
    path and the sha256 the report links."""
    from kcs_core.pdfimg import require_recorded_source

    run_dir = Path(run_dir)
    field_id = _as_text(field.get("field_id")) or "field"
    src = require_recorded_source(run_dir, field.get("source"))
    rect = _rect_numbers(field.get("rect") or field.get("locator"))
    if rect is None:
        raise EvalError(
            [
                f"no region rect recorded for {field_id}: a region image is "
                "rendered from the field's structured locator, never from a "
                "guessed rectangle (D-12)"
            ]
        )
    target = region_image_path(run_dir, field_id)
    if target.exists():
        raise EvalError(
            [
                f"region image already exists: {target}; a corrected clip is a "
                "new versioned file (D-16)"
            ]
        )
    try:
        doc = pymupdf.open(str(src))
    except Exception as e:  # pymupdf's own error types, one named outcome
        raise EvalError([f"cannot open the recorded source for {field_id}: {src} ({e})"]) from e
    try:
        if not 1 <= _page_number(field) <= doc.page_count:
            raise EvalError(
                [
                    f"page {_page_number(field)} is outside {src.name} "
                    f"({doc.page_count} page(s)): no clip is invented for a page "
                    "the source does not have (D-12)"
                ]
            )
        pix = doc[_page_number(field) - 1].get_pixmap(
            clip=pymupdf.Rect(*rect), matrix=pymupdf.Matrix(2, 2)
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        pix.save(str(target))
    finally:
        doc.close()
    return {"path": str(target), "sha256": sha256_file(target)}


#: The report's own artefacts and the kind each one is evidence AS (D-07).
EVIDENCE_ARTEFACTS = (
    ("eval/catalog.json", "catalog"),
    ("eval/gold.json", "gold"),
    ("eval/scores.json", "scores"),
    ("eval/host_log.json", "host_log"),
    ("eval/report.md", "report"),
    ("eval/report.xlsx", "report_workbook"),
)


def evidence_links(run_dir) -> list[dict]:
    """Every local artefact this run's acceptance rests on, with its sha256
    (AGY-02, D-07): the catalogue, the locked gold, the score, the host-log
    extract, the report pair and EVERY region image — the exact form the engineer
    can re-hash. An artefact that is not there is absent rather than invented,
    and nothing here leaves the machine (D-12)."""
    run_dir = Path(run_dir)
    links = [
        {"kind": kind, "path": str(path), "sha256": sha256_file(path)}
        for rel, kind in EVIDENCE_ARTEFACTS
        if (path := run_dir / rel).is_file()
    ]
    links.extend(
        {"kind": "region", "path": str(png), "sha256": sha256_file(png)}
        for png in sorted(regions_dir(run_dir).glob("*.png"))
    )
    return links


def _rel_path(run_dir, value) -> str:
    """A recorded local path as a run-relative POSIX link (gold_sheet_rel shape).
    A path that does not resolve INSIDE the run is dropped rather than printed:
    the report links run evidence, never an absolute machine location (D-12)."""
    text = _as_text(value).strip()
    if not text:
        return ""
    try:
        rel = Path(text).resolve().relative_to(Path(run_dir).resolve())
    except (OSError, ValueError):
        return ""
    return str(rel).replace("\\", "/")


def _page_sort(page) -> tuple:
    """Pages order as NUMBERS when they are numbers, so page 2 precedes page 10."""
    text = _as_text(page)
    return (0, int(text)) if text.isdigit() else (1, text)


def _error_sort_key(row: list) -> tuple:
    """D-11: the report's error rows walk by file, then page, then region, so an
    engineer checks every error at one location before moving on."""
    return (row[0], _page_sort(row[1]), row[2])


def _error_rows(run_dir, scores: dict) -> list[list]:
    """The D-11/D-12 error rows of the CURRENT score, in report form: file,
    page, region, class, gold ↔ extractor_original, both locators, and a local
    region image PATH (never an embedded picture)."""
    rows = [
        [
            _as_text(row.get("file")),
            _as_text(row.get("page")),
            _as_text(row.get("region")),
            _as_text(row.get("error_class")),
            _as_text(row.get("gold")),
            _as_text(row.get("extractor_original")),
            _as_text(row.get("locator_gold")),
            _as_text(row.get("locator_extractor")),
            _rel_path(run_dir, row.get("image")),
        ]
        for row in scores.get("errors") or []
    ]
    rows.sort(key=_error_sort_key)
    return rows


def _score_rows(run_dir) -> list[list]:
    """The Điểm rows of the CURRENT score (EVAL-02, D-10): one row per group, one
    per label/table series inside it, and one naming the sample-size limits. The
    ratios stay the Decimal strings the scorer recorded — a report cell never
    re-floats a score."""
    scores = _load_json(score_path(run_dir))
    if not scores:
        return []
    rows: list[list] = []
    for group in GROUPS:
        record = (scores.get("groups") or {}).get(group)
        if not record:
            continue
        rows.append(
            [
                group,
                _as_text(record.get("kind")),
                record.get("exactness"),
                record.get("coverage"),
                record.get("gt_correct"),
                _as_text(record.get("manual_rate")),
                _as_text(record.get("status")),
            ]
        )
        for kind in KINDS:
            series = record.get(kind) or {}
            rows.append(
                [
                    group,
                    f"{kind} series",
                    series.get("exactness"),
                    series.get("coverage"),
                    series.get("gt_correct"),
                    "",
                    _as_text(series.get("status")),
                ]
            )
    limits = scores.get("sample_limits") or {}
    if limits:
        rows.append(
            [
                "sample_limits",
                f"{limits.get('n_documents', 0)} document(s) / "
                f"{limits.get('n_fields', 0)} field(s)",
                "",
                "",
                "",
                "",
                _as_text(limits.get("note")),
            ]
        )
    return rows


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


def _render_markdown(run_dir: Path, rows: list[dict], generated: str, disputes) -> str:
    """The D-09/D-10 Markdown: the per-requirement table IS the opening section, so
    the first thing a reader sees is conclusion + evidence + blockers per
    requirement, never one word PASS (D-10).

    A D-16 gold dispute is a TICKET section beside the locked answers: it is
    printed, never applied, and the gold itself is not opened for write here."""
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
            f"| {row['id']} | {row['status']} | {row['evidence']} | {'; '.join(row['blockers'])} |"
        )
    if disputes:
        lines += [
            "",
            "## Phiếu kiểm đáp án / Gold dispute tickets (D-16)",
            "",
            "| field_id | reason | at |",
            "| --- | --- | --- |",
        ]
        lines += [
            f"| {_as_text(row.get('field_id'))} | {_as_text(row.get('reason'))} | "
            f"{_as_text(row.get('at'))} |"
            for row in disputes
        ]
        lines += [
            "",
            "- Phiếu này KHÔNG sửa `gold.json` và không đổi điểm của lượt đã khóa: "
            "nghi vấn được kiểm lại từ hồ sơ gốc ở một lượt riêng (D-16).",
        ]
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
    same Trạng thái rows, the Điểm the scorer recorded (one row per group, one per
    label/table series, one naming the sample-size limits), and the Lỗi sheet
    grouped by file/page/region with the gold ↔ extractor ↔ locator columns and a
    run-relative image path per row (D-10, D-11, D-12). A run with no score yet
    keeps both sheets headers-only. No PDF is produced for this report (D-09) and
    nothing is embedded: a linked artefact stays a file the engineer can re-hash."""
    run_dir = Path(run_dir)
    md_path = _refuse_eval_xlsx(run_dir, md_path or (run_dir / "eval" / "report.md"))
    xlsx_path = _refuse_eval_xlsx(run_dir, xlsx_path or (run_dir / "eval" / "report.xlsx"))
    rows = requirement_rows(run_dir)
    scores = _load_json(score_path(run_dir)) or {}
    generated = datetime.now().astimezone().isoformat()

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(
        _render_markdown(run_dir, rows, generated, load_gold_disputes(run_dir)),
        encoding="utf-8",
    )

    wb = Workbook()
    status_ws = _open_sheet(wb, "Trạng thái", REPORT_HEADERS, first=True)
    for row in rows:
        status_ws.append([row["id"], row["status"], row["evidence"], "; ".join(row["blockers"])])
    score_ws = _open_sheet(wb, "Điểm", SCORE_HEADERS, first=False)
    for row in _score_rows(run_dir):
        score_ws.append(row)
    error_ws = _open_sheet(wb, "Lỗi", ERROR_HEADERS, first=False)
    for row in _error_rows(run_dir, scores):
        error_ws.append(row)
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(xlsx_path))
    wb.close()

    return {
        "generated_at": generated,
        "markdown": str(md_path),
        "workbook": str(xlsx_path),
        "requirements": {row["id"]: row["status"] for row in rows},
        "evidence": evidence_links(run_dir),
    }
