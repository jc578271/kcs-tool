"""05-02 KCS dossier orchestration: the plain checking workbook (DOC-03).

write_checking projects the persisted Phase 4 run tree (remaining.json,
remaining_volume.json, previews/*.json) into a tidy three-sheet .xlsx:
Theo lý trình (one row per station), Khoảng AEA (from/to, L, A1, A2 and
core V_core with adjacent V_check/delta formulas), and Lớp K (one row per
station/lift/component).

Design rules from D-14..D-17:
- Core area/volume cells are stored numeric values; the V_check and delta
  columns are Excel cross-check formulas that never feed accepted values (D-16).
- A paused run still emits a DRAFT workbook; a run whose sources are locked,
  or whose output path already exists, refuses the write (D-17, D-09).
- checking_blocked collects every unresolved row (mismatch/overrun/
  excluded/not-approved/no-remaining-row); non-empty means official XLSM/PDF
  fill must refuse later and the workbook is titled (DRAFT).

This module owns the checking path and later JSON sidecars. It never touches
Excel COM, never calls compute_aea, and never saves a .xlsm (host/core split,
CLAUDE.md). openpyxl is safe here only because we build a NEW plain .xlsx.
"""

import json
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook

from kcs_core.profile import summary_hash
from kcs_core.run import verify_sources

THEO_HEADERS = ["STT", "Lý trình", "canonical_id", "area", "status", "warnings"]
AEA_HEADERS = ["Từ", "Đến", "L", "A1", "A2", "V_core", "V_check", "delta"]
LOP_K_HEADERS = [
    "component_id",
    "section_id",
    "k_class",
    "lift_index",
    "side",
    "configured_thickness",
    "actual_thickness",
    "width_target",
    "width_achieved",
    "area",
    "partial",
    "clipped",
    "warnings",
    "preview_hash",
]
DRAFT_TITLE = "Theo lý trình (DRAFT)"
BLOCK_STATUSES = {"mismatch", "overrun"}
UNRESOLVED_SECTION_STATUSES = {"excluded", "not approved"}


class DossierError(Exception):
    """Domain error with an errors: list[str] (same shape as ReconcileError)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _load_json(path: Path) -> dict | None:
    """Load a UTF-8 JSON file; None when the file is absent."""
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _num(value) -> float | None:
    """Decimal-as-string persistence -> number for a stored checking cell.

    Converts via Decimal then str to a float ONLY at the openpyxl boundary
    (float(str(d)) is the plan-sanctioned form). Never builtin round().
    """
    if value is None:
        return None
    return float(str(Decimal(str(value))))


def checking_blocked(run_dir: Path) -> list[str]:
    """Reasons that keep official XLSM/PDF closed (D-17).

    One reason per remaining.json row with status mismatch/overrun, per
    areas.json section kind with status excluded/not approved, and per
    requested station that has no remaining row.
    """
    reasons: list[str] = []

    remaining = _load_json(run_dir / "remaining.json")
    rem_rows = (remaining or {}).get("rows", []) or []
    for row in rem_rows:
        status = row.get("status")
        if status in BLOCK_STATUSES:
            station = (row.get("station") or {}).get("original") or "?"
            reasons.append(f"{station}: {status}")

    areas = _load_json(run_dir / "areas.json")
    if areas:
        for sec_id, sec in (areas.get("sections") or {}).items():
            for kind_cat, kind in (sec.get("kinds") or {}).items():
                status = kind.get("status")
                if status in UNRESOLVED_SECTION_STATUSES:
                    reasons.append(f"{sec_id}/{kind_cat}: {status}")

    run = _load_json(run_dir / "run.json") or {}
    wanted = [s.get("canonical_id") for s in run.get("stations", [])]
    if wanted:
        have = {r.get("station", {}).get("canonical_id") for r in rem_rows}
        for cid in wanted:
            if cid not in have:
                reasons.append(f"{cid}: requested station has no remaining row")

    return reasons


def write_checking(
    run_dir: Path,
    out_path: Path | None = None,
    *,
    k_class: str | None = None,
    start: str | None = None,
    end: str | None = None,
    draft: bool | None = None,
) -> Path:
    """Write the per-station checking workbook and return its path.

    out_path defaults to run_dir/dossier/checking-DRAFT.xlsx (draft) or
    checking.xlsx. Never overwrites an existing output, never writes a .xlsm,
    and refuses a source-locked run (D-09, T-05-01, D-17). A paused run (no
    gate tokens) is allowed and simply yields a DRAFT workbook.
    """
    run_dir = Path(run_dir)

    if verify_sources(run_dir) == "locked":
        raise DossierError(
            ["run sources are locked; refusing to write a checking workbook (D-13)"]
        )

    if draft is None:
        draft = bool(checking_blocked(run_dir))

    if out_path is None:
        dossier = run_dir / "dossier"
        name = "checking-DRAFT.xlsx" if draft else "checking.xlsx"
        out_path = dossier / name
    else:
        out_path = Path(out_path)

    if out_path.suffix.lower() == ".xlsm":
        raise DossierError(
            [f"checking workbook must be .xlsx, not {out_path.suffix} (T-05-01)"]
        )
    if out_path.exists():
        raise DossierError([f"checking workbook already exists: {out_path} (D-09)"])

    wb = Workbook()
    _fill_theo(wb, run_dir, draft)
    _fill_aea(wb, run_dir)
    _fill_lop_k(wb, run_dir)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    return out_path


def _fill_theo(wb: Workbook, run_dir: Path, draft: bool) -> None:
    """Theo lý trình: one row per remaining.json station, DRAFT title/prefix."""
    ws = wb.active
    ws.title = DRAFT_TITLE if draft else "Theo lý trình"
    ws.append(THEO_HEADERS)

    remaining = _load_json(run_dir / "remaining.json")
    rows = (remaining or {}).get("rows", []) or []
    for i, row in enumerate(rows, start=1):
        st = row.get("station") or {}
        checkpoints = row.get("checkpoints") or []
        remaining_after = row.get("remaining_after_current")
        ws.append(
            [
                i,
                st.get("original"),
                st.get("canonical_id"),
                _num(remaining_after),
                row.get("status"),
                "; ".join(str(cp) for cp in checkpoints),
            ]
        )


def _fill_aea(wb: Workbook, run_dir: Path) -> None:
    """Khoảng AEA: one row per remaining_after interval; V_core stored number,
    V_check/delta adjacent Excel cross-check formulas (D-14, D-16)."""
    ws = wb.create_sheet("Khoảng AEA")
    ws.append(AEA_HEADERS)

    rv = _load_json(run_dir / "remaining_volume.json")
    intervals = (rv or {}).get("intervals", {}) or {}
    alias = (
        "remaining_after_current"
        if "remaining_after_current" in intervals
        else (next(iter(intervals), None))
    )
    for interval in (intervals.get(alias) if alias else None) or []:
        ws.append(
            [
                interval.get("from_m"),
                interval.get("to_m"),
                _num(interval.get("length")),
                _num(interval.get("a1")),
                _num(interval.get("a2")),
                _num(interval.get("volume")),
            ]
        )
        r = ws.max_row
        # L *(A1 + A2) / 2 using that row's L / A1 / A2 cells; delta = V_check - V_core.
        ws.cell(row=r, column=7, value=f"=C{r}*(D{r}+E{r})/2")
        ws.cell(row=r, column=8, value=f"=G{r}-F{r}")


def _fill_lop_k(wb: Workbook, run_dir: Path) -> None:
    """Lớp K: one row per previews/*.json component; preview_hash traces the
    row back to the Phase 4 lift cut (D-15). Decimal fields stay full
    precision — never rounded here (report rounding is 05-04 XLSM mapped cells)."""
    ws = wb.create_sheet("Lớp K")
    ws.append(LOP_K_HEADERS)

    previews_dir = run_dir / "previews"
    if not previews_dir.is_dir():
        return
    for preview_file in sorted(previews_dir.glob("*.json")):
        preview = _load_json(preview_file) or {}
        section_id = preview.get("section_id")
        preview_hash = summary_hash(preview)
        for comp in preview.get("components", []) or []:
            ws.append(
                [
                    comp.get("component_id"),
                    section_id,
                    comp.get("k_class"),
                    comp.get("lift_index"),
                    comp.get("side"),
                    _num(comp.get("configured_thickness")),
                    _num(comp.get("actual_thickness")),
                    _num(comp.get("width_target")),
                    _num(comp.get("width_achieved")),
                    _num(comp.get("area")),
                    comp.get("partial"),
                    comp.get("clipped"),
                    "; ".join(str(w) for w in comp.get("warnings") or []),
                    preview_hash,
                ]
            )
