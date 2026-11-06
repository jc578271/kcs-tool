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
  non-approved-kind/no-remaining-row); non-empty means official XLSM/PDF
  fill must refuse later and the workbook is titled (DRAFT).

This module owns the checking path and later JSON sidecars. It never touches
Excel COM, never calls compute_aea, and never saves a .xlsm (host/core split,
CLAUDE.md). openpyxl is safe here only because we build a NEW plain .xlsx.
"""

import hashlib
import json
import os
import re
import shutil
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook

from kcs_core import office, template_map
from kcs_core.area import AreaError
from kcs_core.golden import GoldenProfile
from kcs_core.golden_gate import GoldenGateError, assert_official_writable
from kcs_core.profile import official_provenance, summary_hash, token_valid
from kcs_core.run import verify_sources
from kcs_core.station import Station, parse_station
from kcs_core import workspace as workspace_paths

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
# A section kind resolves only with status approved (area.py emits exactly
# approved/unavailable/excluded); any other status — unavailable and excluded
# included — blocks the gate, so vocabulary drift fails closed (gap 9, D-17).
TERMINAL_SECTION_STATUSES = {"approved"}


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


def _write_json_atomic(path: Path, payload) -> Path:
    """Write payload as UTF-8 JSON to path atomically (temp file + os.replace).

    A crash mid-write can never truncate the target: the payload is written to
    a uniquely named temp file in the same directory, then os.replace moves it
    onto the target. On any exception the temp file is removed and the error
    re-raised, so a failed write leaves the previous file intact and no stray
    temp files (I9)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{os.getpid()}.tmp"
    try:
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(tmp, path)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return path


def checking_blocked(run_dir: Path) -> list[str]:
    """Reasons that keep official XLSM/PDF closed (D-17).

    One reason per remaining.json row with status mismatch/overrun, per
    areas.json section kind whose status is anything other than approved (a
    kind resolves only with status approved — unavailable and excluded both
    block, per D-17), and per requested station that has no remaining row.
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
                if status not in TERMINAL_SECTION_STATUSES:
                    reasons.append(f"{sec_id}/{kind_cat}: {status}")

    run = _load_json(run_dir / "run.json") or {}
    wanted = [s.get("canonical_id") for s in run.get("stations", [])]
    if wanted:
        have = {(r.get("station") or {}).get("canonical_id") for r in rem_rows}
        for cid in wanted:
            if cid not in have:
                reasons.append(f"{cid}: requested station has no remaining row")

    return reasons


def write_checking(
    run_dir: Path,
    out_path: Path | None = None,
    *,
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
    if "remaining_after_current" not in intervals:
        raise DossierError(
            [
                "remaining_volume.json lacks the remaining_after_current series; "
                "refusing to fill the AEA sheet (I8)"
            ]
        )
    for interval in intervals["remaining_after_current"] or []:
        ws.append(
            [
                _num(interval.get("from_m")),
                _num(interval.get("to_m")),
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


# ---------------------------------------------------------------------------
# DOC-01 official XLSM projection: write gate, mapped projection, fill_dossier
# (D-01..D-09). Core remains the numeric authority; Excel COM is the host.
# ---------------------------------------------------------------------------


def assert_dossier_writable(
    run_dir: Path,
    range_id: str,
    output_path: Path | None = None,
) -> None:
    """Refuse an official XLSM write until sources are active, the checking
    workbook reports no unresolved rows, Phase 3 confirm tokens and the lift
    range gate pass, and an output path stays under the run with a .xlsm
    suffix and is never a recorded source (D-09, D-17, T-05-01, T-05-03)."""
    run_dir = Path(run_dir)
    status = verify_sources(run_dir)
    if status != "active":
        raise DossierError([f"run is {status}; refusing an official XLSM (D-13)"])
    blocked = checking_blocked(run_dir)
    if blocked:
        raise DossierError([f"official XLSM write blocked: {reason} (D-17)" for reason in blocked])
    try:
        assert_official_writable(run_dir, range_id=range_id)
    except (AreaError, GoldenGateError) as e:
        raise DossierError(list(e.errors)) from e

    if output_path is not None:
        op = Path(output_path)
        op = op if op.is_absolute() else (run_dir / op)
        resolved = op.resolve()
        manifest = _load_json(run_dir / "run.json") or {}
        for rec in manifest.get("sources", []):
            if resolved == Path(rec["path"]).resolve():
                raise DossierError([f"output path {resolved} is a recorded source (T-05-01)"])
        if not resolved.is_relative_to(run_dir.resolve()):
            raise DossierError([f"output path {resolved} escapes the run directory (T-05-03)"])
        if resolved.suffix.lower() != ".xlsm":
            raise DossierError([f"output path must end in .xlsm: {resolved}"])
    return None


def _ref_row(ref) -> int:
    """Row number from a single-cell ref like 'N4' -> 4 (for row grouping)."""
    digits = re.sub(r"\D", "", str(ref))
    return int(digits) if digits else 0


def _cell_key(cell: dict) -> tuple:
    return (_ref_row(cell.get("ref", "")), cell.get("sheet", ""), cell.get("ref", ""))


def _station_original(label) -> str:
    res = parse_station(str(label))
    return res.original if isinstance(res, Station) else str(label)


def _station_metres(label) -> Decimal | None:
    """Canonical metres of a station label; None when it does not parse (D-12)."""
    res = parse_station(str(label))
    return res.metres if isinstance(res, Station) else None


def _identity_values(cell_map: dict, run_dir: Path, start: str, end: str, station_count: int) -> dict:
    """Identity writable cells grounded in the real workbook (review C2).

    In HS B2 / Muc luc D2 receive numeric start metres; In HS D2 / Muc luc E2
    receive numeric end metres. No run label is ever written into an identity
    cell, and a mapped identity cell with no grounded value raises (fail-closed)
    instead of inventing a fallback — DATA B2:B5 and PYC O3/O4/M9 hold project
    constants and VLOOKUP keys, never run data."""
    start_m = _station_metres(start)
    end_m = _station_metres(end)
    lookup = {
        ("In HS", "B2"): _num(start_m),
        ("Muc luc", "D2"): _num(start_m),
        ("In HS", "D2"): _num(end_m),
        ("Muc luc", "E2"): _num(end_m),
    }
    out: dict[str, dict] = {}
    for wi in cell_map.get("writable_inputs", []):
        if wi.get("role") == "identity":
            key = (wi["sheet"], wi["ref"])
            if key not in lookup:
                raise DossierError(
                    [f"identity cell {wi['sheet']}!{wi['ref']} has no grounded value (D-02)"]
                )
            out.setdefault(wi["sheet"], {})[wi["ref"]] = lookup[key]
    return out


def _remaining_intervals(rv: dict | None) -> list[dict]:
    """remaining_volume.json intervals for the nền remaining_after series.

    Refuses (never a first-series fallback) when the remaining_after_current
    alias is absent, so the wrong volume series can never feed the official
    XLSM fill projection (I8)."""
    if not rv:
        return []
    intervals = rv.get("intervals", {}) or {}
    if "remaining_after_current" not in intervals:
        raise DossierError(
            [
                "remaining_volume.json lacks the remaining_after_current series; "
                "refusing to project intervals (I8)"
            ]
        )
    return intervals["remaining_after_current"] or []


def _official_station_rows(rem_rows: list[dict], start: str, end: str) -> list[dict]:
    """Remaining rows of the OFFICIAL station band: the closed [start, end].

    CR-01/D-04: remaining.json is the whole ingested table (reconcile_run's
    producer shape is unchanged); fill is the clip/validate consumer. In order:
    1. unparseable start/end labels refuse (WR-01) — before any projection, so
       the explicit --template path can never ClearContents identity cells;
    2. a row whose metres cannot be read refuses — a skipped endpoint would
       empty or shift the band, so nothing is silently dropped;
    3. rows are clipped to start_m <= metres <= end_m (closed interval, DOC-01
       adjacency) and sorted by metres, so positional mapping is chainage
       order, never ingested order;
    4. an empty filtered set refuses (no cover over an empty or wrong band);
    5. first/last kept metres must equal the requested start/end metres — the
       cover identity and the mapped band must describe one station set (D-03).
    Rows outside [start, end] are the real producer shape: clipped, never
    written, and never by themselves a refusal (K95 subrange of a lot-wide
    table)."""
    start_m = _station_metres(start)
    end_m = _station_metres(end)
    unparseable = [
        label for label, m in ((start, start_m), (end, end_m)) if m is None
    ]
    if unparseable:
        raise DossierError(
            [
                f"unparseable station label {label!r}; cannot resolve the "
                f"requested chainage range (WR-01)"
                for label in unparseable
            ]
        )

    kept: list[tuple[Decimal, dict]] = []
    for i, row in enumerate(rem_rows):
        station = row.get("station") or {}
        raw = station.get("metres") or station.get("canonical_id")
        label = station.get("original") or f"row {i}"
        try:
            metres = Decimal(str(raw))
        except (ArithmeticError, ValueError):
            raise DossierError(
                [f"remaining row {label}: cannot read station metres (CR-01)"]
            ) from None
        if start_m <= metres <= end_m:
            kept.append((metres, row))
    kept.sort(key=lambda pair: pair[0])
    if not kept:
        raise DossierError(
            [
                f"no remaining.json station inside [{start_m}..{end_m}]; "
                f"requested {start} - {end} (CR-01)"
            ]
        )
    first_m, last_m = kept[0][0], kept[-1][0]
    if first_m != start_m or last_m != end_m:
        raise DossierError(
            [
                f"official band {first_m}..{last_m} does not span the requested "
                f"{start_m}..{end_m}; the cover identity and the station band "
                f"must describe one range (D-03)"
            ]
        )
    return [row for _, row in kept]


def _fill_station_inputs(cell_map: dict, rem_rows: list[dict]) -> dict[str, dict]:
    """Station_input writable cells: row i (ascending) takes station row i's
    numeric metres (canonical_id through _num — Lýtrinh!N is the numeric VLOOKUP
    key column; a label string breaks C4/E4/KL!D13 and cascades #VALUE! through
    the mapped derived chain, review C1); refs beyond the remaining.json list are
    cleared to None (D-04)."""
    cells = [wi for wi in cell_map.get("writable_inputs", []) if wi.get("role") == "station_input"]
    out: dict[str, dict] = {}
    for i, wi in enumerate(sorted(cells, key=_cell_key)):
        value = None
        if i < len(rem_rows):
            value = _num((rem_rows[i].get("station") or {}).get("canonical_id"))
        out.setdefault(wi["sheet"], {})[wi["ref"]] = value
    return out


def _fill_station_areas(cell_map: dict, rem_rows: list[dict]) -> dict[str, dict]:
    """Station_area writable cells: row i (ascending) takes station row i's
    remaining area through _num (numbers cross COM, never Decimal strings,
    review W6); refs beyond the data are cleared to None (D-04)."""
    cells = [wi for wi in cell_map.get("writable_inputs", []) if wi.get("role") == "station_area"]
    out: dict[str, dict] = {}
    for i, wi in enumerate(sorted(cells, key=_cell_key)):
        value = None
        if i < len(rem_rows):
            value = _num(rem_rows[i].get("remaining_after_current"))
        out.setdefault(wi["sheet"], {})[wi["ref"]] = value
    return out


def lift_components(run_dir: Path, k_class: str) -> list[dict]:
    """previews/*.json components matching k_class (empty when none; D-15)."""
    k_class = k_class.upper()
    comps: list[dict] = []
    previews_dir = run_dir / "previews"
    if not previews_dir.is_dir():
        return comps
    for p in sorted(previews_dir.glob("*.json")):
        preview = _load_json(p) or {}
        for comp in preview.get("components", []) or []:
            if (comp.get("k_class") or "").upper() == k_class:
                comps.append(comp)
    return comps


def _fill_lift_inputs(cell_map: dict, lift_comps: list[dict]) -> dict[str, dict]:
    """lift_input writable cells: row i takes component i's area through _num
    (numbers cross COM, never Decimal strings — review W6); excess cleared (D-04)."""
    cells = [wi for wi in cell_map.get("writable_inputs", []) if wi.get("role") == "lift_input"]
    out: dict[str, dict] = {}
    for i, wi in enumerate(sorted(cells, key=_cell_key)):
        value = None
        if i < len(lift_comps):
            value = _num(lift_comps[i].get("area"))
        out.setdefault(wi["sheet"], {})[wi["ref"]] = value
    return out


def _derived_expected(cell_map: dict, rem_rows: list[dict], intervals: list[dict]) -> dict[str, dict]:
    """Every derived_formulas ref with its core report value (D-03/D-04).

    In-range refs take round_report(remaining/volume) values; refs on cleared
    (out-of-range) rows expect None so a leftover sample number becomes a
    mapped diff. Formula refs are never writable inputs."""
    profile = GoldenProfile()
    areas: list = []
    for r in rem_rows:
        v = r.get("remaining_after_current")
        areas.append(str(profile.round_report(Decimal(str(v)))) if v is not None else None)
    lengths = [str(profile.round_report(Decimal(str(i["length"])))) for i in intervals]
    volumes = [str(profile.round_report(Decimal(str(i["volume"])))) for i in intervals]
    total = (
        str(profile.round_report(sum((Decimal(str(i["volume"])) for i in intervals), Decimal(0))))
        if intervals
        else None
    )
    sources = {
        "per_station_area": areas,
        "interval_length": lengths,
        "interval_volume": volumes,
    }
    out: dict[str, dict] = {}
    for role, cells in cell_map.get("derived_formulas", {}).items():
        src = sources.get(role, [])
        ordered = sorted(cells, key=_cell_key)
        for i, cell in enumerate(ordered):
            value = src[i] if i < len(src) else (total if role == "printed_total" and i == 0 else None)
            out.setdefault(cell["sheet"], {})[cell["ref"]] = value
    return out


def mapped_projection(run_dir: Path, k_class: str, start: str, end: str) -> tuple[dict, dict]:
    """Project the persisted run tree onto the committed cell map (D-01..D-04).

    Returns (writes, derived_expected): writes holds only writable_inputs
    values (identity + station/lift inputs; stale rows None; derived_formulas
    refs never written), and derived_expected holds every derived_formulas ref
    keyed by sheet/ref with its core report value (None for out-of-range rows).
    No geometry or AEA is recomputed here."""
    run_dir = Path(run_dir)
    k_class = k_class.upper()
    cell_map = template_map.load_cell_map(k_class)
    remaining = _load_json(run_dir / "remaining.json") or {}
    rem_rows = remaining.get("rows", []) or []
    # CR-01: the official band is the closed [start, end] clip of the whole
    # ingested table — validated (empty/endpoint/unparseable refuse) before any
    # projection, so identity cells can never be written from an unverified set.
    official = _official_station_rows(rem_rows, start, end)
    rv = _load_json(run_dir / "remaining_volume.json")
    intervals = _remaining_intervals(rv)

    writes: dict[str, dict] = {}
    for part in (
        _identity_values(cell_map, run_dir, start, end, len(official)),
        _fill_station_inputs(cell_map, official),
        _fill_station_areas(cell_map, official),
        _fill_lift_inputs(cell_map, lift_components(run_dir, k_class)),
    ):
        for sheet, refs in part.items():
            writes.setdefault(sheet, {}).update(refs)

    return writes, _derived_expected(cell_map, official, intervals)


def _unique_staging(staging_dir: Path) -> Path:
    """A clearly non-final staging .xlsm path that never collides (D-05/D-09).

    Always DIAGNOSTIC-prefixed so a staged workbook can never be mistaken for
    an accepted dossier; promotion to the accepted stem is 05-05."""
    base = staging_dir / "DIAGNOSTIC"
    candidate = base.with_suffix(".xlsm")
    n = 2
    while candidate.exists():
        candidate = staging_dir / f"DIAGNOSTIC-{n}.xlsm"
        n += 1
    return candidate


def _write_cell_diff(run_dir: Path, report) -> Path:
    """Persist run_dir/dossier/cell_diff.json (first + every remaining diff,
    ensure_ascii False indent 2) — the plan declines a result.py writer."""
    payload = {
        "first": (
            {"sheet": report.first.sheet, "ref": report.first.ref,
             "core": report.first.core, "excel": report.first.excel}
            if report.first
            else None
        ),
        "count": len(report.diffs),
        "diffs": [
            {"sheet": d.sheet, "ref": d.ref, "core": d.core, "excel": d.excel}
            for d in report.diffs
        ],
    }
    path = run_dir / "dossier" / "cell_diff.json"
    return _write_json_atomic(path, payload)


def fill_dossier(
    run_dir: Path,
    range_id: str,
    k_class: str,
    start: str,
    end: str,
    templates_root: Path | None = None,
    explicit: Path | None = None,
) -> Path:
    """Clone + fill the matching K95/K98 XLSM gated on sources, approvals,
    fingerprint/capacity, and a clean core-vs-Excel cell diff (DOC-01, D-01..D-09).

    Returns the staged .xlsm path on a clean diff (no accepted stem written —
    promotion is 05-05). On any mapped diff it leaves the DIAGNOSTIC-prefixed
    clone, writes cell_diff.json, and raises DossierError (D-05)."""
    run_dir = Path(run_dir)
    k_class = k_class.upper()
    templates_root, explicit = workspace_paths.dossier_template_paths(
        run_dir, templates_root=templates_root, template=explicit
    )

    cell_map = template_map.load_cell_map(k_class)
    writes, derived_expected = mapped_projection(run_dir, k_class, start, end)

    rem_rows = (_load_json(run_dir / "remaining.json") or {}).get("rows", []) or []
    # CR-01: guards walk the same official (range-clipped) rows the projection
    # wrote — a lot-wide remaining.json must not block a subrange that fits,
    # and the counts below are the filtered band, never the raw table.
    official = _official_station_rows(rem_rows, start, end)
    station_count = len(official)
    lift_count = len(lift_components(run_dir, k_class))
    intervals = _remaining_intervals(_load_json(run_dir / "remaining_volume.json"))

    # shortfall guards (review C3, gap 4): data beyond the mapped band must
    # never reach COM — stale sample rows cannot survive toward promotion.
    mapped_station_rows = {
        _ref_row(wi["ref"])
        for wi in cell_map.get("writable_inputs", [])
        if wi.get("role") == "station_input"
    }
    if len(official) > len(mapped_station_rows):
        raise DossierError(
            [
                f"requested {len(official)} stations exceed mapped station rows "
                f"{len(mapped_station_rows)} (D-04)"
            ]
        )
    # derived-band gate (CR-01 asymmetry): stations beyond the committed
    # derived per_station_area cells could be written without a derived check,
    # so refuse instead of inventing extra dtich cells (K95: 11 derived vs 29
    # writable rows; K98: 9 vs 106).
    derived_cells = cell_map.get("derived_formulas", {}).get("per_station_area", [])
    if len(official) > len(derived_cells):
        raise DossierError(
            [
                f"requested {len(official)} stations exceed derived "
                f"per_station_area cells {len(derived_cells)} (D-04)"
            ]
        )
    mapped_interval_refs = cell_map.get("derived_formulas", {}).get("interval_length", [])
    if len(intervals) > len(mapped_interval_refs):
        raise DossierError(
            [
                f"requested {len(intervals)} intervals exceed mapped interval refs "
                f"{len(mapped_interval_refs)} (D-04)"
            ]
        )

    template = template_map.select_template(
        templates_root, k_class, start, end,
        explicit=explicit, station_count=station_count, lift_count=lift_count,
    )
    fp = template_map.fingerprint(template)
    fperr = template_map.validate_fingerprint(fp, cell_map)
    if fperr:
        raise DossierError([f"{msg}" for msg in fperr])

    staging_dir = run_dir / "dossier" / "staging"
    staging_dir.mkdir(parents=True, exist_ok=True)
    staging = _unique_staging(staging_dir)
    assert_dossier_writable(run_dir, range_id, output_path=staging)

    derived_refs: dict[str, list[str]] = {
        sheet: sorted(refs) for sheet, refs in derived_expected.items()
    }
    # read-back diff (review C2): every written writable cell is read back and
    # compared in the same cell_diff as the derived expectations, so an
    # incorrect or unwritten cell cannot pass a clean diff (D-03).
    for sheet, refs in writes.items():
        derived_refs.setdefault(sheet, []).extend(refs)
    results = office.fill_and_recalc(template, staging, writes, derived_refs)
    # per-sheet union of derived expectations and written values (a flat
    # {**derived_expected, **writes} would let a writes sheet dict overwrite the
    # derived sheet dict and drop derived refs from the comparison)
    merged: dict[str, dict] = {}
    for sheet in set(derived_expected) | set(writes):
        merged[sheet] = {**derived_expected.get(sheet, {}), **writes.get(sheet, {})}
    report = template_map.cell_diff(merged, results)
    _write_cell_diff(run_dir, report)

    if report.diffs:
        raise DossierError(
            [
                f"mapped core-vs-Excel diff at {report.first.sheet}!{report.first.ref}"
                f" (core {report.first.core} vs excel {report.first.excel}); "
                f"kept DIAGNOSTIC staging {staging} and cell_diff.json; "
                f"{len(report.diffs)} mapped diff(s) remain (D-05)"
            ]
        )
    return staging


# ---------------------------------------------------------------------------
# DOC-02 print manifest + content-bound approval (D-10, D-11, D-12)
# print_manifest.json / dossier_approvals.json are written here (dossier.py),
# not in result.py (PATTERNS.md MOD declined).
# ---------------------------------------------------------------------------


def _write_print_manifest(run_dir: Path, manifest: dict) -> Path:
    """Persist run_dir/dossier/print_manifest.json (inspectable, D-11/D-12)."""
    path = run_dir / "dossier" / "print_manifest.json"
    return _write_json_atomic(path, manifest)


def build_manifest(run_dir: Path, staged_xlsm: Path, template: Path) -> dict:
    """Build the ordered print manifest from the template macro print set (D-10).

    order = print_set_from_macro(template); an empty set raises (DOC-02 empty).
    inspect_print_layout reads each listed sheet's print area/page/blankness in
    macro order. A listed sheet with a missing/empty print area or a blank used
    range blocks export: print_manifest.json is written anyway (inspectable)
    and then DossierError names every bad sheet — the sheet is never dropped
    from the list (D-12)."""
    run_dir = Path(run_dir)
    order = template_map.print_set_from_macro(template)
    if not order:
        raise DossierError(
            ["empty print set from template macro; refusing to build a manifest (DOC-02)"]
        )
    layout = office.inspect_print_layout(Path(staged_xlsm), order)

    warnings: list[str] = []
    errors: list[str] = []
    for row in layout:
        if not row.get("print_area") or row.get("blank"):
            msg = (
                f"print-set sheet {row['name']}: missing/invalid print area or "
                f"blank rendered page (D-12)"
            )
            warnings.append(msg)
            errors.append(msg)

    manifest = {"order": order, "sheets": layout, "warnings": warnings}
    _write_print_manifest(run_dir, manifest)
    if errors:
        raise DossierError(errors)
    return manifest


def manifest_token(manifest: dict, reviewer: str = "human", driver: str = "cli") -> dict:
    """Content-bound print_manifest approval token (D-11) with D-14 provenance;
    action mirrors the legacy classifier rule (gate as action) so the row keeps
    matching current_hashes key dossier:print_manifest."""
    return {
        "summary_hash": summary_hash(manifest),
        "approved": True,
        **official_provenance(
            gate="print_manifest",
            action="print_manifest",
            summary_text="print manifest approved for the staged XLSM fill",
            canonical_payload=manifest,
            reviewer=reviewer,
            driver=driver,
        ),
    }


def write_dossier_approvals(run_dir: Path, token: dict) -> Path:
    """Append one approval token to run_dir/dossier_approvals.json (ledger).

    One ledger file per gate set keeps manifest/PDF/other approvals valid
    independently; mirrors write_lift_approvals shape (PATTERNS.md)."""
    run_dir = Path(run_dir)
    path = run_dir / "dossier_approvals.json"
    ledger: list = []
    if path.exists():
        ledger = json.loads(path.read_text(encoding="utf-8"))
    ledger.append(token)
    return _write_json_atomic(path, ledger)


def _last_dossier_token(run_dir: Path, gate: str) -> dict | None:
    """Most recent dossier_approvals token for a gate; None when absent."""
    path = run_dir / "dossier_approvals.json"
    if not path.exists():
        return None
    ledger = json.loads(path.read_text(encoding="utf-8"))
    for tok in reversed(ledger):
        if tok.get("gate") == gate:
            return tok
    return None


# ---------------------------------------------------------------------------
# DOC-02 print-set PDF + unique-stem pair promotion (D-05, D-09, D-12, D-13).
# The core counts PDF pages with a stdlib byte scan (T-05-SC: no pymupdf).
# ---------------------------------------------------------------------------


def _pdf_page_count(path: Path) -> int:
    """Number of page objects in a PDF via a stdlib byte scan (T-05-SC).

    Counts /Type /Page minus /Type /Pages so the catalog node is not counted as
    a page, tolerating both the spaced and no-space byte spellings of the type
    token (gap 10). The page token is matched as a substring (no word boundary)
    so the /Type /Pages tree node is counted once in the page total and then
    subtracted — the same prefix-subtraction the original single-spelling count
    performed. Zero bytes -> 0 (empty)."""
    data = Path(path).read_bytes()
    if not data:
        return 0
    page = len(re.findall(rb"/Type\s*/Page", data))
    pages = len(re.findall(rb"/Type\s*/Pages", data))
    return page - pages


def _unique_staging_pdf(staging_dir: Path) -> Path:
    """Clearly non-final staging .pdf path that never collides (D-05/D-09)."""
    base = staging_dir / "DIAGNOSTIC"
    candidate = base.with_suffix(".pdf")
    n = 2
    while candidate.exists():
        candidate = staging_dir / f"DIAGNOSTIC-{n}.pdf"
        n += 1
    return candidate


def _unique_stem_paths(out_dir: Path, stem: str) -> tuple[Path, Path]:
    """Never-overwrite (stem).xlsm/.pdf pair; -2, -3, ... on collision (D-09)."""
    xlsm = out_dir / f"{stem}.xlsm"
    pdf = out_dir / f"{stem}.pdf"
    n = 2
    while xlsm.exists() or pdf.exists():
        xlsm = out_dir / f"{stem}-{n}.xlsm"
        pdf = out_dir / f"{stem}-{n}.pdf"
        n += 1
    return xlsm, pdf


_KM_PART = r"Km\s*\d+\+\d+(?:[.,]\d+)?|Km\s*\d{3,6}"
_RANGE_SPAN = re.compile(rf"\s*({_KM_PART})\s*[-–]\s*({_KM_PART})\s*", re.I)
_KM_TOKEN = re.compile(_KM_PART, re.I)


def _promotion_stem(template: Path, start_original: str, end_original: str) -> str:
    """Template-style stem with the filename range replaced by the requested
    original station labels, keeping the dossier/đợt prefix (D-09)."""
    name = Path(template).stem
    m = _RANGE_SPAN.search(name)
    if m:
        span = m.start(), m.end()
    else:
        toks = list(_KM_TOKEN.finditer(name))
        if not toks:
            raise DossierError(
                [f"cannot find a Km range in template name: {name} (D-09)"]
            )
        span = toks[0].start(), toks[-1].end()
    stem = name[: span[0]] + f"{start_original}-{end_original}" + name[span[1]:]
    return stem.strip()


def export_dossier_pdf(
    run_dir: Path,
    range_id: str,
    staged_xlsm: Path,
) -> Path:
    """Export the staged printing PDF gated on approvals and a clean cell diff.

    assert_dossier_writable first (D-17), refuses any mapped cell diff (D-05),
    requires a manifest and a token_valid print_manifest approval for the
    current manifest (D-11). Exports via office.export_pdf in manifest order
    and compares _pdf_page_count to the approved manifest page total. A
    mismatch or zero pages raises leaving both staged files (D-12/D-13).
    On success writes run_dir/dossier/print_preview.json (compact page
    count/order) and returns the staged .pdf."""
    run_dir = Path(run_dir)
    assert_dossier_writable(run_dir, range_id)

    diff_path = run_dir / "dossier" / "cell_diff.json"
    if not diff_path.exists():
        raise DossierError(
            [
                "no cell_diff.json; run kcs dossier --fill first to produce a "
                "clean cell diff before exporting a PDF (D-05)"
            ]
        )
    diff = _load_json(diff_path)
    if not isinstance(diff, dict):
        raise DossierError(
            [
                "cell_diff.json is null or not a diff report; re-run "
                "kcs dossier --fill to produce a clean cell diff (D-05)"
            ]
        )
    if diff.get("diffs"):
        raise DossierError(
            [
                f"{len(diff['diffs'])} mapped cell diff(s) remain; refusing to "
                f"export a PDF (D-05)"
            ]
        )

    manifest = _load_json(run_dir / "dossier" / "print_manifest.json")
    if not manifest:
        raise DossierError(["no print_manifest.json; run build_manifest first (D-11)"])
    tok = _last_dossier_token(run_dir, "print_manifest")
    if not tok or not token_valid(tok, manifest):
        raise DossierError(
            ["stale or missing print_manifest approval; approve the manifest first (D-11)"]
        )

    order = manifest.get("order")
    if not order:
        raise DossierError(
            [
                "print_manifest.json has no non-empty order; refusing to export "
                "an arbitrary page sequence (DOC-02)"
            ]
        )

    staging_dir = run_dir / "dossier" / "staging"
    staging_dir.mkdir(parents=True, exist_ok=True)
    pdf = _unique_staging_pdf(staging_dir)
    office.export_pdf(Path(staged_xlsm), pdf, order)

    count = _pdf_page_count(pdf)
    expected = sum(int(s.get("page_count") or 0) for s in manifest["sheets"])
    if count == 0 or count != expected:
        raise DossierError(
            [
                f"PDF page count {count} != approved manifest {expected}; kept "
                f"staging {pdf}; fix print areas and re-approve the manifest (D-12/D-13)"
            ]
        )

    preview = {
        "page_count": count,
        "order": order,
        "staged_xlsm_sha256": hashlib.sha256(Path(staged_xlsm).read_bytes()).hexdigest(),
    }
    _write_json_atomic(run_dir / "dossier" / "print_preview.json", preview)
    return pdf


def pdf_token(meta: dict, reviewer: str = "human", driver: str = "cli") -> dict:
    """Content-bound final PDF approval token (D-13) with D-14 provenance. meta
    carries order, page_count and pdf_sha256."""
    return {
        "summary_hash": summary_hash(meta),
        "approved": True,
        **official_provenance(
            gate="pdf",
            action="pdf",
            summary_text=(
                f"final PDF approved ({meta.get('page_count')} pages, "
                f"sha256 {str(meta.get('pdf_sha256'))[:12]})"
            ),
            canonical_payload=meta,
            reviewer=reviewer,
            driver=driver,
        ),
    }


def promote_pair(
    run_dir: Path,
    range_id: str,
    staged_xlsm: Path,
    staged_pdf: Path,
    template: Path,
    start_original: str,
    end_original: str,
    reviewer: str = "human",
    driver: str = "cli",
) -> tuple[Path, Path]:
    """Promote the staged XLSM/PDF to a unique template-style stem in
    run_dir/dossier/ without overwriting anything (D-09, T-05-01).

    Requires a pdf approval that is valid against the current print_preview.json
    plus the staged pdf's sha256 (D-13). Before any copy the staged XLSM is
    re-verified against the staged_xlsm_sha256 recorded at export (gap 8: a
    staging edit between fill and promote refuses), the staged PDF must exist
    and be non-empty (DOC-02 empty edge), and assert_dossier_writable binds the
    same content-bound range token to the promoted destination (T-05-08-02).
    Both official files share one stem (template name with its Km range replaced
    by requested originals) and are byte-copied from staging only; existing
    paths get -2, -3, ... Suffixes. Source templates and existing accepted paths
    are never written."""
    run_dir = Path(run_dir)

    preview = _load_json(run_dir / "dossier" / "print_preview.json")
    if not preview:
        raise DossierError(
            ["no print_preview.json; run export_dossier_pdf and approve first (D-13)"]
        )
    recorded_sha = preview.get("staged_xlsm_sha256")
    if not recorded_sha:
        raise DossierError(
            [
                "print_preview.json lacks staged_xlsm_sha256; re-run "
                "export_dossier_pdf before promoting (D-13)"
            ]
        )
    xlsm_path = Path(staged_xlsm)
    current_sha = hashlib.sha256(xlsm_path.read_bytes()).hexdigest()
    if current_sha != recorded_sha:
        raise DossierError(
            [
                f"staged XLSM sha256 changed since export (recorded {recorded_sha}, "
                f"current {current_sha}); refusing to promote (D-13)"
            ]
        )
    pdf_path = Path(staged_pdf)
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise DossierError(
            [f"staged PDF missing or empty: {pdf_path}; refusing to promote (DOC-02)"]
        )
    meta = dict(preview)
    meta["pdf_sha256"] = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    tok = _last_dossier_token(run_dir, "pdf")
    if not tok or not token_valid(tok, meta):
        raise DossierError(
            ["stale or missing pdf approval; approve the pdf first (D-13)"]
        )

    stem = _promotion_stem(Path(template), start_original, end_original)
    out_dir = run_dir / "dossier"
    xlsm_out, pdf_out = _unique_stem_paths(out_dir, stem)
    assert_dossier_writable(run_dir, range_id, output_path=xlsm_out)
    shutil.copy2(xlsm_path, xlsm_out)
    shutil.copy2(pdf_path, pdf_out)
    # record both promoted shas in the approval ledger (T-05-08-02) with the
    # D-14 provenance block (action mirrors the legacy gate-as-action rule)
    xlsm_sha = hashlib.sha256(xlsm_out.read_bytes()).hexdigest()
    pdf_sha = hashlib.sha256(pdf_out.read_bytes()).hexdigest()
    write_dossier_approvals(
        run_dir,
        {
            "approved": True,
            "xlsm_sha256": xlsm_sha,
            "pdf_sha256": pdf_sha,
            **official_provenance(
                gate="promote",
                action="promote",
                summary_text=f"dossier pair promoted to {xlsm_out.stem}",
                canonical_payload={"xlsm_sha256": xlsm_sha, "pdf_sha256": pdf_sha},
                reviewer=reviewer,
                driver=driver,
            ),
        },
    )
    return xlsm_out, pdf_out
