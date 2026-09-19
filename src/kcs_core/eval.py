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


def _catalog_body(stored: dict) -> dict:
    """The hashed identity body (D-01) — no status/version/blockers, and the
    hold-out list is the engineer's, never a copy of run.json sources."""
    return {
        "sources": list(stored.get("sources") or []),
        "regions": list(stored.get("regions") or []),
        "matching_rules_version": MATCHING_RULES_VERSION,
        "extractor_version": CORE_VERSION,
        "config_version": stored.get("config_version") or CONFIG_VERSION,
        "reviewer": stored.get("reviewer"),
        "recheck": stored.get("recheck"),
        "gold_sheet": stored.get("gold_sheet"),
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


def _stamp(status: str, body: dict, blockers: list) -> dict:
    """The body with its status and content-derived version (culvert_reconcile.
    _stamp shape): re-preparing an unchanged catalogue rewrites one identical
    artefact instead of minting a version nobody can distinguish."""
    return {
        **body,
        "status": status,
        "version": f"{status}-{summary_hash(body)[:12]}",
        "blockers": list(blockers),
    }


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
    payload = _stamp(status, body, blockers)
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
