"""QTY-04 nền-only remaining reconstruction (D-01..D-04).

Reconcile the BVTC-minus-sum-of-prior-nền balance against the workbook Còn lại
while never mixing lề (shoulder) into any operand. The three reconstructed
values (remaining_before_current, current_lot, remaining_after_current) are
computed at full Decimal precision, never clamped, and a disagreement with the
workbook con_lai pauses at a named checkpoint instead of silently fixing the
reconstruction (D-01). The current lot is the explicit user-selected set of
approved k_region IDs (D-03). Overrun stays signed and gated (D-04).
"""

import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from kcs_core.result import load_tabular, write_remaining, write_remaining_volume
from kcs_core.run import verify_sources
from kcs_core.tabular import SeriesMapping, TabularMapping, TabularTable, TableRow


class ReconcileError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class ReconcileMapping:
    """Workbook column roles for one run. le lists shoulder (lề) aliases and is
    the ONLY excluded role: a le alias must never be an operand (D-01, T-04-04)."""

    bvtc: str
    prior_nen: list[str]
    current_nen: str | None = None
    tong_nt: str | None = None
    con_lai: str | None = None
    le: list[str] = field(default_factory=list)


@dataclass
class ReconcileRow:
    station: object
    bvtc_nen: Decimal
    prior_nen_total: Decimal
    remaining_before_current: Decimal
    selected_k_region_ids: list[str]
    current_lot: Decimal
    remaining_after_current: Decimal
    workbook_con_lai: Decimal | None
    workbook_tong_nt: Decimal | None
    status: str  # ok | mismatch | overrun
    overrun_magnitude: Decimal | None
    checkpoints: list[str]
    operands: list[str]


def _dec(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _validate_roles(mapping: ReconcileMapping, errors: list[str]) -> None:
    """Fail-closed role map validation (A4, T-04-04): a le alias is never an
    operand, BVTC must not be empty, and no alias may be reused across two roles
    (which would make an operand ambiguous). All problems collect into one."""
    # A4: empty BVTC is a missing role, never a zero remaining_before.
    if not mapping.bvtc or not mapping.bvtc.strip():
        errors.append("BVTC role is empty; failing closed (A4)")

    le = set(mapping.le)
    if mapping.bvtc in le:
        errors.append(f"lề alias {mapping.bvtc} is mapped as BVTC; refusing (D-01)")
    for a in mapping.prior_nen:
        if a in le:
            errors.append(f"lề alias {a} is mapped as prior nền; refusing (D-01)")
    if mapping.current_nen and mapping.current_nen in le:
        errors.append(
            f"lề alias {mapping.current_nen} is mapped as current nền; refusing (D-01)"
        )

    # A4: duplicate alias across any two roles is ambiguous.
    seen: dict[str, str] = {}
    roles: list[tuple[str, str | None]] = (
        [("BVTC", mapping.bvtc)]
        + [("prior nền", a) for a in mapping.prior_nen]
        + [("current nền", mapping.current_nen)]
        + [("Tổng NT", mapping.tong_nt)]
        + [("Còn lại", mapping.con_lai)]
    )
    for role, alias in roles:
        if alias is None or not alias:
            continue
        if alias in seen:
            errors.append(
                f"ambiguous mapping: alias {alias} used for both {seen[alias]} "
                f"and {role} (A4)"
            )
        else:
            seen[alias] = role


def reconcile_station(
    mapping: ReconcileMapping,
    areas,
    selected_k_region_ids: list[str],
    k_region_areas,
    station=None,
) -> ReconcileRow:
    """Reconstruct one nền row. areas maps alias -> Decimal/str; k_region_areas
    maps selected region id -> Decimal/str. Missing operands raise, never become
    Decimal 0. remaining_after is preserved signed (D-04)."""
    errors: list[str] = []
    _validate_roles(mapping, errors)

    def get(alias, label):
        if alias is None:
            return None
        if alias not in areas:
            errors.append(f"missing area for {label} alias {alias}")
            return None
        return _dec(areas[alias])

    bvtc = get(mapping.bvtc, "BVTC")
    prior_vals = [get(a, "prior nền") for a in mapping.prior_nen]
    for a, v in zip(mapping.prior_nen, prior_vals):
        if v is None:
            errors.append(f"missing area for prior nền alias {a}")
    con_lai = get(mapping.con_lai, "Còn lại")
    tong_nt = get(mapping.tong_nt, "Tổng NT")
    kvals: list[Decimal] = []
    for sid in selected_k_region_ids:
        if sid not in k_region_areas:
            errors.append(f"missing k_region area for {sid} (D-03)")
        else:
            kvals.append(_dec(k_region_areas[sid]))
    if errors:
        raise ReconcileError(errors)

    remaining_before = bvtc - sum(prior_vals, Decimal(0))
    current_lot = sum(kvals, Decimal(0))
    remaining_after = remaining_before - current_lot
    overrun_magnitude = -remaining_after if remaining_after < 0 else None

    status = "ok"
    checkpoints: list[str] = []
    if remaining_after < 0:
        status = "overrun"  # overrun takes precedence over a workbook mismatch
    if con_lai is not None and remaining_after != con_lai:
        if status == "ok":
            status = "mismatch"
        checkpoints.append("workbook_con_lai_mismatch")
    if tong_nt is not None and remaining_before != tong_nt:
        if status == "ok":
            status = "mismatch"
        checkpoints.append("workbook_tong_nt_mismatch")

    operands = [mapping.bvtc] + list(mapping.prior_nen) + ["current_lot"]
    return ReconcileRow(
        station=station,
        bvtc_nen=bvtc,
        prior_nen_total=sum(prior_vals, Decimal(0)),
        remaining_before_current=remaining_before,
        selected_k_region_ids=list(selected_k_region_ids),
        current_lot=current_lot,
        remaining_after_current=remaining_after,
        workbook_con_lai=con_lai,
        workbook_tong_nt=tong_nt,
        status=status,
        overrun_magnitude=overrun_magnitude,
        checkpoints=checkpoints,
        operands=operands,
    )


def load_k_region_areas(run_dir) -> dict[str, Decimal]:
    """Read areas.json approved k_region components into id -> Decimal.

    Maps every approved k-region component_id (which for the first lobe equals
    the region-level id) and a region-level aggregate `<sid>-<kind>` -> total.
    Existing/design envelope kinds and excluded or unavailable kinds are skipped
    (D-03): an unselected confirmed region is simply not present, so current_lot
    only ever sums the IDs the user picked. Returns {} cleanly when areas.json
    does not exist yet."""
    path = Path(run_dir) / "areas.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, Decimal] = {}
    for sid, sec in data.get("sections", {}).items():
        for kind, k in sec.get("kinds", {}).items():
            if kind in ("existing-design", "existing-asbuilt", "design-asbuilt"):
                continue  # envelope kinds are not current-lot K regions (D-03)
            if k.get("status") != "approved":
                continue
            for comp in k.get("components", []):
                cid = comp.get("component_id")
                if cid:
                    out[cid] = _dec(comp["area"])
            total = k.get("total")
            if total is not None:
                out[f"{sid}-{kind}"] = _dec(total)
    return out


def remaining_hash(rows: list[ReconcileRow]) -> str:
    """Hash of the canonical remaining payload (same base write_remaining uses
    for remaining_payload_hash) so an overrun approval token binds to the exact
    rows (D-04, T-04-05)."""
    from kcs_core.profile import summary_hash
    from kcs_core.result import _to_dict

    return summary_hash({"rows": [_to_dict(r) for r in rows]})


def _remaining_approvals(run_dir: Path) -> list[dict]:
    path = run_dir / "remaining_approvals.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _overrun_gate(run_dir: Path, rows: list[ReconcileRow], finalize: bool) -> None:
    """finalize requires, for every overrun row, an approved, hash-matching
    remaining_approvals.json token (D-04, T-04-05). Without the token the run
    stays paused; write_remaining never clamps a negative value."""
    overruns = [r for r in rows if r.status == "overrun"]
    if not overruns or not finalize:
        return
    payload_hash = remaining_hash(rows)
    approved = any(
        t.get("gate") == "overrun"
        and t.get("approved") is True
        and t.get("summary_hash") == payload_hash
        for t in _remaining_approvals(run_dir)
    )
    if not approved:
        stations = ", ".join(str(r.station.original) if r.station else "?" for r in overruns)
        raise ReconcileError(
            [
                f"overrun at {stations}: needs an approved remaining_approvals.json "
                f"overrun token (hash {payload_hash}) before finalize (D-04)"
            ]
        )


def _remaining_table(rows: list[ReconcileRow]) -> TabularTable:
    """The three nền series as a TabularTable so compute_aea owns interval math
    and report rounding (QTY-02 reuse; no second volume formula)."""
    mapping = TabularMapping(
        sheet=None,
        station_col="station",
        areas=[
            SeriesMapping("remaining_before_current", "remaining_before_current"),
            SeriesMapping("current_lot", "current_lot"),
            SeriesMapping("remaining_after_current", "remaining_after_current"),
        ],
    )
    table_rows = [
        TableRow(
            r.station,
            {
                "remaining_before_current": r.remaining_before_current,
                "current_lot": r.current_lot,
                "remaining_after_current": r.remaining_after_current,
            },
            {},
        )
        for r in rows
    ]
    return TabularTable(mapping=mapping, rows=table_rows)


def reconcile_run(
    run_dir,
    mapping: ReconcileMapping,
    selected_k_region_ids: list[str],
    k_region_areas=None,
    start=None,
    end=None,
    finalize=False,
) -> list[ReconcileRow]:
    """Reconcile every tabular row against the nền-only balance. verify_sources
    must be active. Rows are the workbook corroboration: a disagreement with the
    mapped Còn lại / Tổng NT pauses at a named checkpoint (D-01). The workbook
    cell is never copied into a computed field. A signed negative
    remaining_after_current pauses at overrun (D-04); finalize requires a
    matching approval token. With start/end the three nền series run through
    compute_aea into remaining_volume.json."""
    run_dir = Path(run_dir)
    status = verify_sources(run_dir)
    if status != "active":
        raise ReconcileError([f"run is {status}; refusing to reconcile remaining"])
    table = load_tabular(run_dir)
    if not table.rows:
        raise ReconcileError(["empty table: no stations"])
    if k_region_areas is None:
        k_region_areas = load_k_region_areas(run_dir)

    rows: list[ReconcileRow] = []
    for row in table.rows:
        rows.append(
            reconcile_station(
                mapping, dict(row.areas), selected_k_region_ids, k_region_areas,
                station=row.station,
            )
        )

    write_remaining(run_dir, rows)
    _overrun_gate(run_dir, rows, finalize)

    if start and end:
        from kcs_core.calc import compute_aea

        result = compute_aea(
            _remaining_table(rows),
            start,
            end,
            series=["remaining_before_current", "current_lot", "remaining_after_current"],
        )
        write_remaining_volume(run_dir, result)
    return rows
