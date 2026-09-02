"""QTY-04 nền-only remaining reconstruction (D-01..D-04).

Reconcile the BVTC-minus-sum-of-prior-nền balance against the workbook Còn lại
while never mixing lề (shoulder) into any operand. The three reconstructed
values (remaining_before_current, current_lot, remaining_after_current) are
computed at full Decimal precision, never clamped, and a disagreement with the
workbook con_lai pauses at a named checkpoint instead of silently fixing the
reconstruction (D-01). Full mismatch/overrun gates land in 04-03.
"""

from dataclasses import dataclass, field
from decimal import Decimal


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
    le = set(mapping.le)

    # T-04-04: a le alias is never a nền operand role.
    if mapping.bvtc in le:
        errors.append(f"lề alias {mapping.bvtc} is mapped as BVTC; refusing (D-01)")
    for a in mapping.prior_nen:
        if a in le:
            errors.append(f"lề alias {a} is mapped as prior nền; refusing (D-01)")
    if mapping.current_nen and mapping.current_nen in le:
        errors.append(
            f"lề alias {mapping.current_nen} is mapped as current nền; refusing (D-01)"
        )
    if errors:
        raise ReconcileError(errors)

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
