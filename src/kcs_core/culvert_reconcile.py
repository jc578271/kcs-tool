"""REC-01..REC-03 culvert BVTC-bóc tách reconciliation (Decimal strings).

One row per comparable line, carrying BOTH sides with their own source
locators, the exact Decimal difference and a status (REC-01). Pairing is a
PROPOSAL keyed on identity — material + component + unit + sorted scope ids
(D-01) — never on a value, never on a workbook filename; a BVTC side that was
never bound is JSON null with a named reason, never a computed 0 (D-16). The
takeoff side is COPIED from `culvert/takeoff/results.json` `qty_native` and is
never recomputed here: only a line that is `ok` and not a `rollup: part` may be
a takeoff quantity, and a line carrying a procurement role is refused rather
than carried (T-12-10, WR-02).

The D-02 group form: when one BVTC total names N takeoff details of the same
material + component + unit, the row is `match_level: "group"` — `bvtc.value`
stays that one total (never back-allocated onto a member as an invented design
value), `takeoff.value` is the Decimal sum of the members that are `ok` and NOT
`rollup: part` (a part is already inside its parent), and every member stays
listed by its own scope_id. An exclusion listed in `exclusions.json` whose
identity matched no takeoff group surfaces as its own unresolved row, because
`takeoff.compute` keys exclusions by scope_id and would otherwise drop it behind
a total (WR-05).

An approved adjustment (D-03) is a COLUMN of one row with its own decision id,
basis and use role — never a write-back into the measured geometry. This module
is NOT the earthwork nền balance (`kcs_core.reconcile`): it shares that module's
shape only — a named error list, Decimal(str) arithmetic and a traceable row —
and imports none of its operand semantics, AEA or report-cell profile.
Intermediate values stay full-precision Decimal and reach JSON as strings;
`difference` is the exact subtraction, never re-quantized (D-15).
"""

import decimal
import hashlib
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from kcs_core import pdfimg, takeoff
from kcs_core.dossier import _write_json_atomic
from kcs_core.profile import official_provenance, summary_hash

#: The closed row vocabulary (REC-01): a state, never a quantity.
ROW_STATUS = ("ok", "pending", "mismatch", "conflict")

#: CUL-06/11-06: a commercial bar/pipe count is never a takeoff quantity.
_PURCHASE_ROLES = ("purchase_qty", "stock_qty", "order_qty")

#: D-03: the closed set of USE roles an approved adjustment may declare. The
#: after-adjustment column replaces no BVTC/takeoff/`expected` number and no
#: purchase base by itself — only a role names such a use, and an unknown role
#: is refused rather than silently accepted as a display value.
ADJUSTMENT_ROLES = ("display_only", "design", "purchase_base", "reference_expected")

#: D-13: the closed set of roles ONE reference expected may carry. A
#: purchase/stock/order count is not one of them — an order number is never a
#: golden expected value, and a filename never sets one either.
REFERENCE_ROLES = ("bvtc", "takeoff", "after_adjustment")

#: DOC-05/D-07: the decision fields ONE purchase rule row must name. The survey
#: (`takeoff.discover_purchase`) emits them JSON null and `compute_purchase`
#: reads them, so the proposal's row shape and the reader that consumes it share
#: this ONE list and can never drift apart. `basis` is the D-05 choice of exactly
#: one of bvtc or takeoff; the rest are the loss allowance, the commercial stock
#: length/unit and the rounding mode/step the engineer still has to ground.
PURCHASE_DECISION_FIELDS = (
    "basis",
    "waste_pct",
    "stock_length",
    "stock_unit",
    "round_mode",
    "round_step",
)


class ReconcileError(Exception):
    """Every problem of one call, collected — never a partial write (V5)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


def _dec(value) -> Decimal:
    """Decimal(str(value)) only — never Decimal(float), never builtin round()."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _load(path):
    path = Path(path)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _slug(text) -> str:
    """A filename-component-safe token: path separators and spaces become '-'
    (T-12-06). Non-ASCII letters (Vietnamese identifiers) are kept."""
    return "".join(c if c.isalnum() or c in "._-" else "-" for c in str(text or ""))


def _identity(material: str, component: str, unit: str, scope_ids) -> str:
    """The D-01 pairing key: material + component + unit + sorted scope ids.
    Never a value, never a filename, never a display name."""
    return json.dumps(
        [material, component, unit, sorted(str(s) for s in scope_ids)],
        ensure_ascii=False,
    )


def rows_path(run_dir) -> Path:
    """run/culvert/reconcile/rows.json, through the run-artifact guard (T-12-06)."""
    path = Path(run_dir) / "culvert" / "reconcile" / "rows.json"
    return pdfimg.require_run_artifact(run_dir, path)


def group_slices(rows) -> dict[str, list[dict]]:
    """rows.json sliced by group_id — the ONE content key a culvert_reconcile
    token hashes (D-04/D-16), shared by the propose op, `op_pending` and the
    audit classifier so all three agree on the same content.

    A row DESELECTED by an earlier group approval (`group_selected: false`) is
    no longer part of its group's content: it keeps its own status and stays
    pending, and the group hashes exactly the rows the engineer kept (D-04)."""
    groups: dict[str, list[dict]] = {}
    for row in rows or []:
        group_id = str(row.get("group_id") or "")
        if group_id and row.get("group_selected") is not False:
            groups.setdefault(group_id, []).append(row)
    return groups


def group_payload(group_id: str, rows) -> dict:
    """The exact dict a culvert_reconcile token hashes and matches."""
    return {"group_id": str(group_id), "rows": list(rows or [])}


# ---------------------------------------------------------------------------
# the two sides, read from persisted artefacts only
# ---------------------------------------------------------------------------


def _bound_cell(cell: dict, *, kind: str, sha: str, sheet, grid_id=None):
    """One persisted reading BOUND to a reconciliation identity, or None.

    A cell with no `binding` is not a BVTC side: identity is what the engineer
    bound to it, never what its value or its workbook name suggests (A7)."""
    binding = cell.get("binding")
    if not isinstance(binding, dict):
        return None
    material = str(binding.get("material") or "")
    component = str(binding.get("component") or "")
    unit = str(binding.get("unit") or "")
    scope_ids = sorted(str(s) for s in (binding.get("scope_ids") or []))
    if not (material and component and unit and scope_ids):
        return None
    cell_id = str(cell.get("id") or "")
    evidence_id = f"{grid_id}:{cell_id}" if grid_id else cell_id
    locator = cell.get("locator") or {}
    source = {
        "kind": kind,
        "sheet": sheet if kind == "xlsx_cell" else None,
        "address": cell.get("address") if kind == "xlsx_cell" else None,
        "page": locator.get("page") if kind != "xlsx_cell" else None,
        "rect": locator.get("bbox") if kind != "xlsx_cell" else None,
        "source_sha256": sha,
        "evidence_id": evidence_id,
        "field_id": evidence_id,
    }
    if cell.get("conflict_group") is not None:
        # WR-04: an engineer-written conflict grouping is a run fact over the
        # unchanged source, and a disagreeing group is a conflict, not a pair.
        source["conflict_group"] = cell.get("conflict_group")
    return {
        "material": material,
        "component": component,
        "unit": unit,
        "scope_ids": scope_ids,
        "range": binding.get("range"),
        "value": cell.get("value"),
        "issue": cell.get("issue"),
        "conflict_group": cell.get("conflict_group"),
        "source": source,
    }


def _bound_cells(run_dir: Path) -> list[dict]:
    """Every bound reading under run/culvert/xlsx/ and run/culvert/grids/.

    Both directories persist the same per-cell shape, so one reader covers the
    xlsx_cell and pdf_grid BVTC kinds; a pdf_word binding lands with the plan
    that proposes word identities (12-02+)."""
    out: list[dict] = []
    for sub, kind in (("xlsx", "xlsx_cell"), ("grids", "pdf_grid")):
        directory = run_dir / "culvert" / sub
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            payload = _load(path) or {}
            sha = str(payload.get("sha256") or "")
            sheet = str(payload.get("sheet") or "") or None
            grid_id = str(payload.get("grid_id") or path.stem) if sub == "grids" else None
            for cell in payload.get("cells") or []:
                bound = _bound_cell(cell, kind=kind, sha=sha, sheet=sheet, grid_id=grid_id)
                if bound is not None:
                    out.append(bound)
    return out


def _takeoff_lines(run_dir: Path) -> list[dict]:
    """Every line of culvert/takeoff/results.json with its eligibility state.

    Nothing is recomputed: `qty_native` is the value the takeoff printed, and
    `unit_native` is the unit it is native to (11-05)."""
    results = _load(run_dir / "culvert" / "takeoff" / "results.json")
    if not isinstance(results, dict):
        return []
    out: list[dict] = []
    for line in results.get("lines") or []:
        scope_id = str(line.get("scope_id") or "")
        unit = str(line.get("unit_native") or line.get("unit") or "")
        material = str(line.get("material") or "")
        component = str(line.get("component") or "")
        if not (scope_id and unit and material and component):
            continue
        roles = line.get("roles") or {}
        out.append(
            {
                "material": material,
                "component": component,
                "unit": unit,
                "scope_ids": [scope_id],
                "scope_id": scope_id,
                "qty_native": line.get("qty_native"),
                "status": str(line.get("status") or ""),
                "rollup": line.get("rollup"),
                "reason": line.get("reason"),
                "formula": line.get("formula"),
                "rule_refs": {"roles": sorted(str(r) for r in roles)},
                "purchase_roles": sorted(r for r in roles if r in _PURCHASE_ROLES),
            }
        )
    return out


# ---------------------------------------------------------------------------
# one row
# ---------------------------------------------------------------------------


def _bvtc_side(cells: list[dict]):
    """The BVTC side of one identity: (value, source, unresolved, conflict).

    Shared by the line row and the D-02 group row so both read a bound cell the
    same way: a bound reading never carries a filename's authority, a disagreeing
    conflict_group is a conflict rather than a chosen winner (WR-04) and a missing
    or unclean reading is a named state, never a 0 (D-16)."""
    unresolved: list[str] = []
    if not cells:
        unresolved.append(
            "BVTC side missing: no bound BVTC reading in run/culvert for this "
            "identity (REC-01)"
        )
        return None, None, unresolved, False
    if len({c["value"] for c in cells}) > 1:
        group = next((c["conflict_group"] for c in cells if c["conflict_group"]), None)
        unresolved.append(
            "the bound BVTC readings of this identity disagree"
            + (f" (conflict_group {group})" if group else "")
            + "; the proposal never picks a winner (WR-04)"
        )
        return None, None, unresolved, True
    winner = cells[0]
    if winner["value"] is None:
        unresolved.append(
            "BVTC side has no reading in the bound cell "
            f"({winner['source'].get('sheet')}!{winner['source'].get('address')}); "
            "a missing reading is never a 0 (D-16)"
        )
    elif winner.get("issue"):
        # Pitfall 4 / 11-REVIEW WR-08: the record says its own reading is not
        # clean, so the row is a decision item rather than a value.
        unresolved.append(
            f"the bound BVTC reading carries the issue {winner['issue']}; "
            "an unclean reading is never an approved value (D-16)"
        )
    return winner["value"], winner["source"], unresolved, False


def _row(parts, cells: list[dict], lines: list[dict]) -> dict:
    material, component, unit, scope_ids = parts
    unresolved: list[str] = []

    bvtc_value, bvtc_source, bvtc_unresolved, conflict = _bvtc_side(cells)
    unresolved.extend(bvtc_unresolved)

    takeoff_out = {"value": None, "scope_id": None, "formula": None, "rule_refs": {}}
    takeoff_value = None
    if not lines:
        unresolved.append(
            "takeoff side missing: no line in takeoff/results.json for this "
            "identity (REC-01)"
        )
    else:
        head = lines[0]
        takeoff_out = {
            "value": None,
            "scope_id": head["scope_id"],
            "formula": head["formula"],
            "rule_refs": head["rule_refs"],
        }
        eligible = [l for l in lines if l["status"] == "ok" and l["rollup"] != "part"]
        if not eligible:
            unresolved.append(
                f"takeoff line {head['scope_id']} is {head['status']}"
                + (f": {head['reason']}" if head.get("reason") else "")
                + "; only an ok, non-part line is a takeoff quantity (T-12-10)"
            )
        elif len(eligible) > 1:
            conflict = True
            unresolved.append(
                f"{len(eligible)} takeoff lines share this identity; the proposal "
                "cannot pick one (REC-01)"
            )
        elif eligible[0]["purchase_roles"]:
            unresolved.append(
                f"takeoff line {eligible[0]['scope_id']} carries procurement "
                "role(s) " + ", ".join(eligible[0]["purchase_roles"]) + ": a "
                "purchase/stock/order count is never the takeoff quantity "
                "(WR-02, T-12-10)"
            )
        else:
            takeoff_value = eligible[0]["qty_native"]
            takeoff_out["value"] = takeoff_value

    difference = None
    if bvtc_value is not None and takeoff_value is not None:
        difference = str(_dec(bvtc_value) - _dec(takeoff_value))

    if unresolved:
        status = "conflict" if conflict else "pending"
    elif difference is not None and _dec(bvtc_value) == _dec(takeoff_value):
        status = "ok"
    else:
        status = "mismatch"
        unresolved.append(
            f"BVTC {bvtc_value} and bóc tách {takeoff_value} differ by "
            f"{difference}; a difference is a decision, never resolved here (D-01)"
        )

    digest = hashlib.sha256(
        _identity(material, component, unit, scope_ids).encode("utf-8")
    ).hexdigest()
    return {
        "row_id": f"rc-{_slug(material)}-{_slug(component)}-{digest[:8]}",
        "group_id": f"rcg-{digest[:8]}",
        "match_level": "line",
        "material": material,
        "component": component,
        "unit": unit,
        "scope": {"scope_ids": list(scope_ids), "range": cells[0]["range"] if cells else None},
        "bvtc": {"value": bvtc_value, "source": bvtc_source},
        "takeoff": takeoff_out,
        "adjustment": {"value": None, "decision_id": None, "note": "", "role": None},
        "after_adjustment": None,
        "difference": difference,
        "status": status,
        "unresolved": unresolved,
    }


def _members(member: dict) -> dict:
    """One D-02 group member: its OWN scope_id and quantity, its rollup state and
    its status. No `bvtc` value is invented per member — the BVTC side of a group
    reconciliation is the one total, never a design value back-allocated onto a
    detail (D-02)."""
    return {
        "scope_id": member["scope_id"],
        "qty_native": member["qty_native"],
        "rollup": member["rollup"],
        "status": member["status"],
        "reason": member["reason"],
        "formula": member["formula"],
    }


def _group_row(parts, cells: list[dict], members: list[dict]) -> dict:
    """D-02: ONE BVTC total against N same-scope takeoff details.

    `match_level: "group"` says out loud that this is a group comparison: the
    BVTC side is the single total, the takeoff side is the Decimal sum of the
    members that are `ok` and NOT `rollup: part` (a part is already inside its
    parent, so it is listed and never added twice), and every member keeps its
    own scope_id, quantity and status. A member that is not `ok` — WR-01: a
    parent listed before its children resolves `missing_operand` — leaves the
    whole group `pending` with that named reason; the digit zero is never
    substituted for it."""
    material, component, unit, scope_ids = parts
    unresolved: list[str] = []
    bvtc_value, bvtc_source, bvtc_unresolved, conflict = _bvtc_side(cells)
    unresolved.extend(bvtc_unresolved)

    blocked = [m for m in members if m["status"] != "ok"]
    addends = [m for m in members if m["status"] == "ok" and m["rollup"] != "part"]
    takeoff_value = None
    if blocked:
        unresolved.append(
            f"group member {blocked[0]['scope_id']} is {blocked[0]['status']}"
            + (f": {blocked[0]['reason']}" if blocked[0].get("reason") else "")
            + "; the group stays pending and a member state is never summed as 0 "
            "(WR-01, D-02)"
        )
    elif not addends:
        unresolved.append(
            "every member of this group is rollup: part — a part is already inside "
            "its parent, so the group has no addend of its own (D-02)"
        )
    else:
        takeoff_value = str(
            sum((_dec(m["qty_native"]) for m in addends), Decimal(0))
        )

    difference = None
    if bvtc_value is not None and takeoff_value is not None:
        difference = str(_dec(bvtc_value) - _dec(takeoff_value))

    if unresolved:
        status = "conflict" if conflict else "pending"
    elif difference is not None and _dec(bvtc_value) == _dec(takeoff_value):
        status = "ok"
    else:
        status = "mismatch"
        unresolved.append(
            f"BVTC total {bvtc_value} and the member sum {takeoff_value} differ by "
            f"{difference}; a difference is a decision, never resolved here (D-01)"
        )

    digest = hashlib.sha256(
        _identity(material, component, unit, scope_ids).encode("utf-8")
    ).hexdigest()
    return {
        "row_id": f"rcg-{_slug(material)}-{_slug(component)}-{digest[:8]}",
        "group_id": f"rcg-{digest[:8]}",
        "match_level": "group",
        "material": material,
        "component": component,
        "unit": unit,
        "scope": {
            "scope_ids": list(scope_ids),
            "range": cells[0]["range"] if cells else None,
        },
        "bvtc": {"value": bvtc_value, "source": bvtc_source},
        "takeoff": {
            "value": takeoff_value,
            "scope_id": None,
            "formula": "group_sum",
            "rule_refs": {
                "member_formulas": sorted(
                    {str(m["formula"]) for m in members if m["formula"]}
                )
            },
        },
        "members": [_members(m) for m in members],
        "adjustment": {"value": None, "decision_id": None, "note": "", "role": None},
        "after_adjustment": None,
        "difference": difference,
        "status": status,
        "unresolved": unresolved,
    }


def _exclusions(run_dir: Path) -> dict[str, dict]:
    """The listed out-of-scope identities of this run, by identity (CUL-08).

    Read from the persisted exclusions.json rather than from any in-memory
    proposal: what the run recorded is what this walk sees."""
    stored = _load(run_dir / "culvert" / "takeoff" / "exclusions.json") or {}
    return {
        str(item.get("identity")): item
        for item in stored.get("items") or []
        if isinstance(item, dict) and item.get("identity")
    }


def _exclusion_row(identity: str, item: dict) -> dict:
    """WR-05: a listed exclusion whose identity matched NO takeoff group.

    `takeoff.compute` applies exclusions by `excluded.get(scope_id)`, so a listed
    identity that is not exactly a scope_id is persisted and never applied. This
    row surfaces it independently of the totals: both sides JSON null, status
    pending, and the reason names the unmatched identity — never a silent drop
    behind a total and never a computed 0."""
    digest = hashlib.sha256(f"exclusion:{identity}".encode("utf-8")).hexdigest()
    return {
        "row_id": f"rc-exclusion-{digest[:8]}",
        "group_id": f"rcg-exclusion-{digest[:8]}",
        "match_level": "exclusion",
        "material": None,
        "component": None,
        "unit": None,
        "scope": {"scope_ids": [], "range": None},
        "bvtc": {"value": None, "source": None},
        "takeoff": {"value": None, "scope_id": None, "formula": None, "rule_refs": {}},
        "adjustment": {"value": None, "decision_id": None, "note": "", "role": None},
        "after_adjustment": None,
        "difference": None,
        "status": "pending",
        "unresolved": [
            f"unmatched exclusion: exclusions.json lists the identity {identity!r} "
            f"({item.get('status')}) but no takeoff group in this run carries it, "
            "so the total never applied it; it is surfaced here rather than "
            "trusted to the totals (WR-05, REC-02)"
        ],
    }


def propose_rows(run_dir) -> dict:
    """Propose one identity-keyed row per comparable line and write rows.json.

    Reads the persisted bound readings and takeoff/results.json only — no
    recompute, no geometry, no approval. A proposal appends no ledger row
    (D-11). A BVTC total whose binding names several scopes of one identity
    becomes ONE `match_level: "group"` row with its members listed (D-02), and a
    listed exclusion that matched no group becomes its own unresolved row
    (WR-05)."""
    run_dir = Path(run_dir)
    target = rows_path(run_dir)

    parts: dict[str, tuple] = {}
    by_bvtc: dict[str, list[dict]] = {}
    for cell in _bound_cells(run_dir):
        key = _identity(cell["material"], cell["component"], cell["unit"], cell["scope_ids"])
        parts.setdefault(key, (cell["material"], cell["component"], cell["unit"], cell["scope_ids"]))
        by_bvtc.setdefault(key, []).append(cell)
    by_takeoff: dict[str, list[dict]] = {}
    by_scope: dict[str, list[dict]] = {}
    for line in _takeoff_lines(run_dir):
        key = _identity(line["material"], line["component"], line["unit"], line["scope_ids"])
        parts.setdefault(key, (line["material"], line["component"], line["unit"], line["scope_ids"]))
        by_takeoff.setdefault(key, []).append(line)
        by_scope.setdefault(line["scope_id"], []).append(line)

    # D-02: a BVTC cell that NAMES several scopes and matches at least two takeoff
    # details of its material+component+unit is a group total. A detail that
    # carries its own BVTC reading is a line pair and never a group member, so a
    # bound detail can never be absorbed into a group and disappear.
    rows: list[dict] = []
    grouped_keys: set[str] = set()
    grouped_scopes: set[str] = set()
    for key in sorted(by_bvtc):
        material, component, unit, scope_ids = parts[key]
        if len(scope_ids) < 2:
            continue
        members: list[dict] = []
        for scope_id in scope_ids:
            for line in by_scope.get(scope_id) or []:
                own_key = _identity(
                    line["material"], line["component"], line["unit"], line["scope_ids"]
                )
                if own_key in by_bvtc:
                    continue
                if (line["material"], line["component"], line["unit"]) != (
                    material,
                    component,
                    unit,
                ):
                    continue
                members.append(line)
        if len(members) < 2:
            continue
        grouped_keys.add(key)
        grouped_scopes.update(m["scope_id"] for m in members)
        rows.append(_group_row(parts[key], by_bvtc[key], members))

    for key in sorted(set(by_bvtc) | set(by_takeoff)):
        if key in grouped_keys:
            continue
        cells = by_bvtc.get(key) or []
        lines = [
            line
            for line in by_takeoff.get(key) or []
            if line["scope_id"] not in grouped_scopes
        ]
        if not cells and not lines:
            continue
        rows.append(_row(parts[key], cells, lines))

    known_scopes = set(by_scope)
    for identity, item in sorted(_exclusions(run_dir).items()):
        if identity in known_scopes:
            continue  # compute already omits it by scope_id: not an unmatched one
        rows.append(_exclusion_row(identity, item))

    payload = {"status": "proposed", "rows": rows}
    _write_json_atomic(target, payload)
    return payload


# ---------------------------------------------------------------------------
# purchase quantities (DOC-05, D-05..D-08)
# ---------------------------------------------------------------------------


def purchase_path(run_dir) -> Path:
    """run/culvert/reconcile/purchase.json, through the run-artifact guard."""
    path = Path(run_dir) / "culvert" / "reconcile" / "purchase.json"
    return pdfimg.require_run_artifact(run_dir, path)


def _purchase_rule_rows(run_dir: Path) -> list[dict] | None:
    """The token_valid purchase rule rows of this run, or None while the table is
    missing or still unapproved (D-07): a surveyed table is not usable until the
    engineer approves it, and an unapproved table never grounds an order number."""
    if not takeoff._token_valid_rule(run_dir, "purchase"):
        return None
    payload = _load(takeoff.rule_path(run_dir, "purchase")) or {}
    return [row for row in payload.get("rules") or [] if isinstance(row, dict)]


def _purchase_base(row: dict, basis: str):
    """The D-05 base of one demand row on the ONE basis its rule chose.

    `after_adjustment` is used ONLY when the row's adjustment declares
    `role: purchase_base` — the after-adjustment column is otherwise a display
    value and never a purchase base (D-03, D-05)."""
    adjustment = row.get("adjustment") or {}
    if str(adjustment.get("role") or "") == "purchase_base":
        return row.get("after_adjustment")
    return (row.get(basis) or {}).get("value")


def _quantize_purchase(value: Decimal, mode_name, step) -> Decimal:
    """Round a purchase quantity by the rule's own mode and step (D-08).

    The mode is the literal `decimal` name the engineer approved (`ROUND_UP` is
    away-from-zero, which is Excel's ROUNDUP for positive quantities;
    `ROUND_HALF_UP` is Excel's ROUND). Never builtin `round()`, never a module
    constant, and never a mode invented from the workbook's cell format."""
    mode = getattr(decimal, str(mode_name or ""), None)
    if mode is None:
        raise ReconcileError(
            [
                f"purchase rounding mode {mode_name!r} is not a decimal rounding "
                "mode; the order quantity cannot be computed (DOC-05, D-08)"
            ]
        )
    step_value = _dec(step)
    if step_value <= 0:
        raise ReconcileError(
            [
                f"purchase rounding step {step!r} must be greater than zero; a "
                "step of 0 would divide by zero (DOC-05, D-08)"
            ]
        )
    return (value / step_value).quantize(Decimal(1), rounding=mode) * step_value


def _purchase_row(rule: dict, demand: list[dict]) -> dict:
    """One purchase row: base, then the loss allowance, then the stock division,
    then the rounding — with the residue shown as arithmetic only (DOC-05, D-06,
    D-08).

    A row missing any decision field stays `pending` and NAMES the missing field:
    the loss allowance is never defaulted to 0 %, the commercial bar length is
    never defaulted to a length and the rounding is never defaulted to ROUND_UP
    (D-07). `purchase_qty` and `remainder` stay JSON null rather than becoming the
    digit zero, and every contributor is listed by its own row_id so one order row
    can be traced to the exact demand it covers."""
    contributors = sorted(str(r.get("row_id") or "") for r in demand)
    row = {
        "rule_id": str(rule.get("rule_id") or ""),
        "material": rule.get("material"),
        "spec": rule.get("spec"),
        "unit": rule.get("unit"),
        "basis": rule.get("basis"),
        "base_qty": None,
        "waste_pct": None,
        "gross_qty": None,
        "stock_length": None,
        "stock_unit": rule.get("stock_unit"),
        "round_mode": None,
        "round_step": None,
        "purchase_qty": None,
        "remainder": None,
        "contributors": contributors,
        "status": "pending",
        "unresolved": [],
    }
    missing = [f for f in PURCHASE_DECISION_FIELDS if rule.get(f) in (None, "")]
    if missing:
        row["unresolved"].append(
            f"purchase rule {row['rule_id']!r} leaves " + ", ".join(missing) + " unset: "
            "a missing basis, loss allowance, commercial bar length or rounding rule "
            "stays MISSING and is named here rather than defaulted to 0 %, to a bar "
            "length or to ROUND_UP (DOC-05, D-07)"
        )
        return row

    basis = str(rule["basis"])
    if basis not in takeoff.PURCHASE_BASES:
        row["unresolved"].append(
            f"purchase rule {row['rule_id']!r} names basis {basis!r}; the only bases "
            "are " + ", ".join(takeoff.PURCHASE_BASES) + " — one purchase row is ONE "
            "basis and bvtc is never summed with takeoff (D-05)"
        )
        return row

    base_total = Decimal(0)
    for demand_row in demand:
        value = _purchase_base(demand_row, basis)
        if value is None:
            row["unresolved"].append(
                f"reconcile row {demand_row.get('row_id')!r} has no {basis} value for "
                "this purchase row"
                + (
                    " (its adjustment does not declare role purchase_base, so the "
                    "after-adjustment column is not a purchase base — D-03)"
                    if str((demand_row.get("adjustment") or {}).get("role") or "")
                    == "purchase_base"
                    else ""
                )
                + "; the digit zero is never substituted (DOC-05, D-05)"
            )
            continue
        base_total += _dec(value)
    if row["unresolved"]:
        return row

    try:
        waste = _dec(rule["waste_pct"])
        stock = _dec(rule["stock_length"])
        gross = base_total + (base_total * waste / Decimal(100))
        purchase_qty = _quantize_purchase(gross / stock, rule["round_mode"], rule["round_step"])
        # ponytail: `stock_length` is a required decision field above, so the
        # plan's "no stock division" remainder branch is unreachable here.
        remainder = gross - purchase_qty * stock
    except decimal.DecimalException as e:
        raise ReconcileError(
            [
                f"purchase arithmetic failed for rule {row['rule_id']!r} over base "
                f"{base_total}: {e} (DOC-05, D-08)"
            ]
        )
    row.update(
        {
            "base_qty": str(base_total),
            "waste_pct": str(waste),
            "gross_qty": str(gross),
            "stock_length": str(stock),
            "round_mode": str(rule["round_mode"]),
            "round_step": str(rule["round_step"]),
            "purchase_qty": str(purchase_qty),
            "remainder": str(remainder),
            "status": "ok",
        }
    )
    return row


def _unmatched_purchase_row(row: dict, reason: str) -> dict:
    """A demand row that cannot become a purchase row, shown as a named pending
    purchase row rather than dropped (DOC-05, D-06)."""
    return {
        "rule_id": None,
        "material": row.get("material"),
        "spec": row.get("spec"),
        "unit": row.get("unit"),
        "basis": None,
        "base_qty": None,
        "waste_pct": None,
        "gross_qty": None,
        "stock_length": None,
        "stock_unit": None,
        "round_mode": None,
        "round_step": None,
        "purchase_qty": None,
        "remainder": None,
        "contributors": [str(row.get("row_id") or "")],
        "status": "pending",
        "unresolved": [reason],
    }


def compute_purchase(run_dir) -> dict:
    """Compute one purchase row per material/spec/unit/basis group (DOC-05).

    The table is built from the PERSISTED reconcile rows and the token_valid
    `purchase` rule table only — `takeoff.compute` is never called and
    takeoff/results.json is never rewritten, so an order number can never replace
    the measured design or takeoff quantity (D-05, T-12-03). Demand is the `ok`
    scope (D-06: a row that is pending, mismatched or in conflict is a decision,
    not a confirmed quantity) and every such row is attributed to exactly ONE
    approved rule row: no matching rule, two matching rules or a takeoff line
    carrying a procurement role (WR-02) leaves a NAMED pending row instead of a
    base, and one group is always ONE basis (D-05). The remainder is arithmetic
    residue only — it is never a cutting plan and never proves that a stock length
    covers every detail (D-08)."""
    run_dir = Path(run_dir)
    stored = _load(rows_path(run_dir))
    rows = (stored or {}).get("rows") or []
    rules = _purchase_rule_rows(run_dir)

    out: list[dict] = []
    groups: dict[tuple, dict] = {}
    for row in rows:
        if row.get("match_level") == "exclusion":
            continue  # a listed out-of-scope identity has no orderable identity
        roles = sorted(
            str(r)
            for r in (
                ((row.get("takeoff") or {}).get("rule_refs") or {}).get("roles") or []
            )
        )
        refused = [r for r in roles if r in _PURCHASE_ROLES]
        if refused:
            out.append(
                _unmatched_purchase_row(
                    row,
                    f"reconcile row {row.get('row_id')!r} carries procurement "
                    "role(s) " + ", ".join(refused) + ": a purchase/stock/order count "
                    "is never a design or takeoff base, so this row is not copied as "
                    "demand (WR-02, T-12-10)",
                )
            )
            continue
        if str(row.get("status") or "") != "ok":
            continue  # not confirmed demand: visible on the reconciliation output
        matches = [
            rule
            for rule in rules or []
            if str(rule.get("material")) == str(row.get("material"))
            and str(rule.get("unit")) == str(row.get("unit"))
        ]
        if len(matches) != 1:
            out.append(
                _unmatched_purchase_row(
                    row,
                    (
                        "no approved purchase rule row covers material "
                        f"{row.get('material')!r} unit {row.get('unit')!r}: propose "
                        "and approve one (kcs culvert --rule-propose --kind purchase)"
                        if not matches
                        else f"{len(matches)} approved purchase rule rows cover "
                        f"material {row.get('material')!r} unit {row.get('unit')!r}; "
                        "the tool never picks one (D-05, D-06)"
                    ),
                )
            )
            continue
        rule = matches[0]
        key = (
            str(rule.get("rule_id") or ""),
            str(rule.get("basis") or ""),
            str(rule.get("material") or ""),
            str(rule.get("spec") or ""),
            str(rule.get("unit") or ""),
        )
        groups.setdefault(key, {"rule": rule, "demand": []})["demand"].append(row)

    out.extend(
        _purchase_row(group["rule"], group["demand"]) for group in groups.values()
    )
    out.sort(key=lambda r: (str(r.get("material") or ""), str(r.get("rule_id") or "")))
    pending: list[dict] = [r for r in out if r["status"] != "ok"]
    if rules is None:
        pending.insert(
            0,
            {
                "rule_id": None,
                "material": None,
                "spec": None,
                "unit": None,
                "basis": None,
                "base_qty": None,
                "waste_pct": None,
                "gross_qty": None,
                "stock_length": None,
                "stock_unit": None,
                "round_mode": None,
                "round_step": None,
                "purchase_qty": None,
                "remainder": None,
                "contributors": [],
                "status": "pending",
                "unresolved": [
                    "no token_valid purchase rule table for this run: propose and "
                    "approve one (kcs culvert --rule-propose --kind purchase) before "
                    "any order quantity is computed (DOC-05, D-07)"
                ],
            },
        )
    payload = {
        "status": "ok" if not pending else "pending",
        "missing_rule": "purchase" if rules is None else None,
        "rows": out,
        "pending": pending,
        "note": (
            "one row per material/spec/unit/basis group, ONE basis per row, Decimal "
            "strings; only an ok reconcile row is confirmed demand and only a "
            "token_valid purchase rule grounds an order quantity (DOC-05, D-05, D-06)"
        ),
    }
    _write_json_atomic(purchase_path(run_dir), payload)
    return payload


# ---------------------------------------------------------------------------
# the adjustment column (D-03) and the group decision (D-04)
# ---------------------------------------------------------------------------


def _find_row(rows: list[dict], row_id) -> dict:
    """The ONE row a row_id names (T-12-03).

    An engineer is shown a row_id and a scope_id, so a row is addressed by
    either — plus a group's scope ids and its member scope ids. Anything but
    exactly one match refuses the whole call: an adjustment must never land on a
    row the engineer did not name."""
    key = str(row_id or "")
    matched: list[dict] = []
    for row in rows or []:
        scope_ids = [
            str(s) for s in ((row.get("scope") or {}).get("scope_ids") or [])
        ]
        member_ids = [str(m.get("scope_id") or "") for m in row.get("members") or []]
        if key and key in {
            str(row.get("row_id") or ""),
            str((row.get("takeoff") or {}).get("scope_id") or ""),
            *scope_ids,
            *member_ids,
        }:
            matched.append(row)
    if len(matched) != 1:
        raise ReconcileError(
            [
                f"no single reconciliation row named {key!r} in rows.json "
                f"({len(matched)} match(es)); propose the rows first "
                "(kcs culvert --reconcile-propose) and name the row_id or its "
                "scope_id (REC-02, T-12-03)"
            ]
        )
    return matched[0]


def _after_adjustment(row: dict, amount: Decimal):
    """The D-03 after-adjustment column, computed into the ROW only, or JSON null.

    The column is the BVTC side plus the approved adjustment and nothing else: it
    replaces no `bvtc`, `takeoff` or `expected` value and no purchase base by
    itself — only a known `role` names such a use (D-03) — and it is written into
    no total. Both sides must be present: a row whose takeoff side is missing
    stays JSON null rather than becoming the BVTC number alone, and the digit
    zero is never substituted. The arithmetic (10 + 0 = 10) is the REC-02
    acceptance body's contract."""
    bvtc = (row.get("bvtc") or {}).get("value")
    takeoff = (row.get("takeoff") or {}).get("value")
    if bvtc is None or takeoff is None:
        return None
    return str(_dec(bvtc) + amount)


def apply_adjustment(
    run_dir, row_id, value, note="", role="display_only", reviewer=None
) -> dict:
    """Record an approved adjustment in its own column (REC-02, D-03).

    Only rows.json is rewritten: the addressed row's `adjustment` carries the
    Decimal string, the basis note, the use role and a decision id hashed over
    the row identity and this decision, so a different value, note, role or
    reviewer is a different decision. `difference` keeps the PRE-adjustment exact
    subtraction, `results.json` and `lines.json` are never opened, and no ledger
    row is appended — an adjustment is a decision recorded on a row, not an
    approval of it (D-11, T-12-03)."""
    run_dir = Path(run_dir)
    role = str(role or "display_only")
    if role not in ADJUSTMENT_ROLES:
        raise ReconcileError(
            [
                f"unknown adjustment role {role!r}; roles: "
                + ", ".join(ADJUSTMENT_ROLES)
                + " — the after-adjustment column replaces no BVTC/takeoff/"
                "expected number and no purchase base unless a known role names "
                "that use (D-03)"
            ]
        )
    key = str(row_id or "")
    if not key:
        raise ReconcileError(["an adjustment needs the row_id it adjusts (REC-02)"])
    try:
        amount = _dec(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ReconcileError(
            [f"adjustment value {value!r} is not a Decimal string (REC-02)"]
        )
    payload = _load(rows_path(run_dir))
    if not isinstance(payload, dict) or not payload.get("rows"):
        raise ReconcileError(
            [
                "no reconciliation rows to adjust: propose them first "
                "(kcs culvert --reconcile-propose; REC-02)"
            ]
        )
    row = _find_row(payload["rows"], key)
    scope_ids = (row.get("scope") or {}).get("scope_ids") or []
    decision_id = summary_hash(
        {
            "row_id": row.get("row_id"),
            "identity": [
                row.get("material"),
                row.get("component"),
                row.get("unit"),
                [str(s) for s in scope_ids],
            ],
            "value": str(amount),
            "note": str(note or ""),
            "role": role,
            "reviewer": str(reviewer or ""),
        }
    )[:16]
    row["adjustment"] = {
        "value": str(amount),
        "decision_id": decision_id,
        "note": str(note or ""),
        "role": role,
        "reviewer": str(reviewer or ""),
    }
    row["after_adjustment"] = _after_adjustment(row, amount)
    _write_json_atomic(rows_path(run_dir), payload)
    return payload


# ---------------------------------------------------------------------------
# the versioned reference set (REC-03, D-13, D-15 step 1)
# ---------------------------------------------------------------------------


def reference_path(run_dir) -> Path:
    """run/culvert/reference.json, through the run-artifact guard (T-12-06)."""
    path = Path(run_dir) / "culvert" / "reference.json"
    return pdfimg.require_run_artifact(run_dir, path)


def _mandatory_scope(run_dir: Path) -> dict:
    """The D-13 mandatory scope of this run: the CONFIRMED culvert components plus
    the reconcile rows the engineer kept (`group_slices`). Derived from what the run
    RECORDED, never from what happens to be complete — otherwise the set would
    shrink to whatever is done and call a partial golden the whole culvert."""
    from kcs_core.culvert import SCOPE_COMPONENTS

    scope = _load(run_dir / "culvert" / "scope.json") or {}
    components = [
        comp
        for comp in SCOPE_COMPONENTS
        if isinstance(scope.get(comp), dict) and scope[comp].get("confirmed") is True
    ]
    stored = _load(rows_path(run_dir)) or {}
    row_ids = sorted(
        str(row.get("row_id") or "")
        for members in group_slices(stored.get("rows")).values()
        for row in members
    )
    return {"components": components, "row_ids": row_ids}


def _recorded_sources(run_dir: Path) -> list[dict]:
    """Every source this run recorded, with what it IS (D-13): the reference set
    names its sources beside its numbers. Only run.json's own records — no file is
    opened and nothing is inferred from a name."""
    manifest = _load(run_dir / "run.json") or {}
    return [
        {
            "path": str(rec.get("path") or ""),
            "sha256": str(rec.get("sha256") or ""),
            "role": Path(str(rec.get("path") or "")).suffix.lstrip(".").lower()
            or "source",
        }
        for rec in manifest.get("sources") or []
        if isinstance(rec, dict)
    ]


def _approved_rules(run_dir: Path) -> tuple[list[dict], list[str]]:
    """The approved rule tables of this run by kind, plus a blocker for every table
    that is present but not approved-and-current: a golden grounded on a rule set
    nobody approved is not a golden (D-13)."""
    approved: list[dict] = []
    blockers: list[str] = []
    if not (run_dir / "culvert" / "rules").is_dir():
        return approved, blockers
    for kind in takeoff.RULE_KINDS:
        path = takeoff.rule_path(run_dir, kind)
        if not Path(path).exists():
            continue
        if not takeoff._token_valid_rule(run_dir, kind):
            blockers.append(
                f"rule table {kind} has no approved-and-current token; approve it "
                "before the reference set closes (D-13)"
            )
            continue
        approved.append({"kind": kind, "summary_hash": summary_hash(_load(path) or {})})
    return approved, blockers


def _effective_tokens(run_dir: Path) -> dict[str, dict]:
    """The culvert_reconcile rows that ARE a current decision for their group
    (D-13/D-15 step 1): approved, and still equal to that group's content now. A
    stale, superseded or rejected row is not a decision at all, so it closes
    nothing — the same `effective` the audit classifier reports."""
    from kcs_core.audit import _current_hashes

    current = _current_hashes(run_dir)
    out: dict[str, dict] = {}
    for row in _load(run_dir / "approvals.json") or []:
        if not isinstance(row, dict) or row.get("gate") != "culvert_reconcile":
            continue
        group_id = str(row.get("group_id") or "")
        if row.get("approved") is True and current.get(
            f"culvert:reconcile:{group_id}"
        ) == row.get("summary_hash"):
            out[group_id] = row  # the append-only ledger: the last current row wins
    return out


def _expected_of(row: dict) -> dict:
    """Which value OF ONE ROW is the golden's expected, and where it is (D-13).

    The expected is the APPROVED BVTC design value, or the after-adjustment column
    when that row's decision declares `role: reference_expected` and so names that
    use itself (D-03). A takeoff measurement is never picked on its own and a
    purchase count never at all — and a row whose chosen side is empty gets JSON
    null with no locator, so the close can name what is missing instead of pinning
    a 0. Nothing here reads a filename."""
    adjustment = row.get("adjustment") or {}
    bvtc_source = (row.get("bvtc") or {}).get("source") or {}
    if str(adjustment.get("role") or "") == "reference_expected":
        return {
            "expected": row.get("after_adjustment"),
            "role": "after_adjustment",
            "locator": {
                **bvtc_source,
                "kind": "adjustment",
                "decision_id": adjustment.get("decision_id"),
                "note": adjustment.get("note") or "",
            },
        }
    value = (row.get("bvtc") or {}).get("value")
    if value is None:
        return {"expected": None, "role": None, "locator": None}
    return {"expected": value, "role": "bvtc", "locator": bvtc_source}


def _reference_rows(run_dir: Path, scope: dict) -> list[dict]:
    """One reference row per mandatory reconcile row (D-13): its expected value
    with the role, the cell/page locator that carries the source sha256 it was
    read from, the decision id that grounds it, and the three sides as the run
    displays them today."""
    stored = _load(rows_path(run_dir)) or {}
    by_id = {str(r.get("row_id") or ""): r for r in stored.get("rows") or []}
    tokens = _effective_tokens(run_dir)
    out: list[dict] = []
    for row_id in scope["row_ids"]:
        row = by_id.get(row_id)
        if row is None:
            out.append(
                {
                    "row_id": row_id,
                    "expected": None,
                    "role": None,
                    "locator": None,
                    "decision_id": None,
                    "status": "gone",
                    "sides": {},
                    "reason": (
                        "the reconcile row this reference row pinned is no longer "
                        "in rows.json"
                    ),
                }
            )
            continue
        picked = _expected_of(row)
        token = tokens.get(str(row.get("group_id") or "")) or {}
        out.append(
            {
                "row_id": row_id,
                "expected": picked["expected"],
                "role": picked["role"],
                "locator": picked["locator"],
                "decision_id": token.get("summary_hash"),
                "status": str(row.get("status") or ""),
                "sides": {
                    "bvtc": (row.get("bvtc") or {}).get("value"),
                    "takeoff": (row.get("takeoff") or {}).get("value"),
                    "after_adjustment": row.get("after_adjustment"),
                },
                "reason": " ".join(row.get("unresolved") or []) or None,
            }
        )
    return out


def _reference_blockers(scope: dict, rows: list[dict], rules_blockers: list) -> list[str]:
    """Why this run's reference set cannot close yet, one line per blocker (D-13).

    All-or-nothing: every mandatory row needs data on BOTH sides (so no row status
    pending or conflict — a missing side, a disagreeing conflict_group and a
    non-clean recorded issue all leave the row pending or conflict and are named
    here by the row's own reason), a currently effective decision, and an expected
    whose role is in the closed vocabulary with a locator carrying the source
    sha256 it came from. Never a purchase count and never a filename."""
    blockers: list[str] = list(rules_blockers)
    if not rows and not scope["components"]:
        blockers.append(
            "the mandatory scope of this run is empty: there is nothing to close, "
            "and an empty set is never called the whole culvert's golden (D-13)"
        )
    for row in rows:
        row_id = row["row_id"]
        if row["decision_id"] is None:
            blockers.append(
                f"mandatory row {row_id} has no currently effective "
                "culvert_reconcile decision: approve its group and keep the row "
                "before the reference set closes (D-13, D-15 step 1)"
            )
        if row["status"] in ("pending", "conflict"):
            blockers.append(
                f"mandatory row {row_id} is {row['status']}: {row['reason']}"
            )
            continue
        if row["expected"] is None:
            blockers.append(
                f"mandatory row {row_id} has no BVTC or after-adjustment value to "
                "pin as its expected; a missing side is never a 0 (D-16)"
            )
            continue
        if row["role"] not in REFERENCE_ROLES:
            blockers.append(
                f"mandatory row {row_id} expected carries role {row['role']!r}; "
                "roles: "
                + ", ".join(REFERENCE_ROLES)
                + " — a purchase/stock/order count is never an expected (D-13, "
                "DOC-05)"
            )
            continue
        if not (row["locator"] or {}).get("source_sha256"):
            blockers.append(
                f"mandatory row {row_id} expected carries no source sha256 in its "
                "locator: a value whose source cannot be pinned is not a golden "
                "(D-13, T-12-02)"
            )
    return blockers


def _reference_facts(run_dir: Path) -> tuple[dict, list[str]]:
    """The whole reference payload this run's persisted artefacts add up to, plus
    the blockers that keep it preparing (D-13). Nothing here is approved."""
    scope = _mandatory_scope(run_dir)
    rules, rules_blockers = _approved_rules(run_dir)
    rows = _reference_rows(run_dir, scope)
    blockers = _reference_blockers(scope, rows, rules_blockers)
    body = {
        "sources": _recorded_sources(run_dir),
        "rows": rows,
        "rules": rules,
        "mandatory_scope": scope,
    }
    return body, blockers


def _stamp(status: str, body: dict, blockers: list) -> dict:
    """The payload with its status and version. The version is derived from the
    CONTENT, so the same set is the same version: re-closing an unchanged set
    rewrites one identical artefact instead of minting a version nobody can
    distinguish, and a token over it stays current."""
    return {
        **body,
        "status": status,
        "version": f"{status}-{summary_hash(body)[:12]}",
        "blockers": list(blockers),
    }


def prepare_reference(run_dir) -> dict:
    """Write the reference set as PREPARING (D-13): the whole derived payload with
    the status that says out loud it is not a golden yet. Called on every refused
    close, so a run that cannot close still shows the engineer exactly what is
    missing."""
    run_dir = Path(run_dir)
    body, blockers = _reference_facts(run_dir)
    payload = _stamp("preparing", body, blockers)
    _write_json_atomic(reference_path(run_dir), payload)
    return payload


def close_reference(
    run_dir, reviewer, driver: str = "cli", human_evidence: dict | None = None
) -> dict:
    """Close the ONE versioned reference set of this run (REC-03, D-13, D-15 step 1).

    One unit, never a partial golden: the whole mandatory scope must be ready
    (`_reference_blockers`), and a refusal rewrites the set as preparing and raises
    with the first blockers instead of closing what is done. On success the set is
    `closed` with the version, the sources and their sha256, one row per expected
    carrying its role, locator, source sha256 and decision id, and the approved rule
    tables. The token is gate culvert_reference — the STEP-1 gate: it licenses no
    file, and `culvert_release` is never written here (D-15)."""
    run_dir = Path(run_dir)
    body, blockers = _reference_facts(run_dir)
    if blockers:
        _write_json_atomic(reference_path(run_dir), _stamp("preparing", body, blockers))
        raise ReconcileError(
            [
                f"the reference set stays preparing: {len(blockers)} blocker(s) over "
                f"{len(body['mandatory_scope']['row_ids'])} mandatory row(s)",
                *blockers,
            ]
        )
    payload = _stamp("closed", body, [])
    _write_json_atomic(reference_path(run_dir), payload)
    token = {
        "status": "closed",
        "version": payload["version"],
        "summary_hash": summary_hash(payload),
        "approved": True,
        "gate": "culvert_reference",
    }
    token.update(
        official_provenance(
            "culvert_reference",
            "culvert_reference_close",
            (
                f"culvert reference set {payload['version']} closed: "
                f"{len(body['rows'])} row(s) over "
                f"{len(body['mandatory_scope']['components'])} confirmed component(s)"
            ),
            payload,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return token


def _evidence_shas(run_dir: Path) -> dict[str, str]:
    """The sha256 the BOUND BVTC evidence carries right now, by evidence id
    (D-13, T-12-02): a reference locator pins the source sha it was read from, so
    a workbook re-read under a new hash is a divergence, not a check."""
    return {
        str(cell["source"].get("evidence_id")): str(
            cell["source"].get("source_sha256") or ""
        )
        for cell in _bound_cells(run_dir)
    }


def verify_reference(run_dir) -> dict:
    """Compare the reference set with what this run DISPLAYS now (REC-03, D-13).

    A set that is not closed is not a golden: it is reported `preparing` with the
    rows and blockers it has rather than compared. A closed set pins one expected
    value per mandatory row with the side it came from and the source sha256 that
    side was read from; this re-reads both and raises on the FIRST divergence,
    naming the row, the expected value, what the run now displays and the locator.
    The test surface is a synthetic labelled fixture only — a live template
    workbook is never an expected value and no KM122 digit is read."""
    run_dir = Path(run_dir)
    stored = _load(Path(run_dir) / "culvert" / "reference.json")
    scope = _mandatory_scope(run_dir)
    rows = _reference_rows(run_dir, scope)
    if not isinstance(stored, dict) or stored.get("status") != "closed":
        return {
            "status": "preparing",
            "version": (stored or {}).get("version"),
            "mandatory_scope": scope,
            "rows": rows,
            "blockers": _reference_blockers(scope, rows, _approved_rules(run_dir)[1]),
        }
    current = {str(row["row_id"]): row for row in rows}
    shas = _evidence_shas(run_dir)
    problems: list[str] = []
    for pinned in stored.get("rows") or []:
        row_id = str(pinned.get("row_id") or "")
        role = str(pinned.get("role") or "")
        locator = pinned.get("locator") or {}
        expected = pinned.get("expected")
        fresh = current.get(row_id)
        if fresh is None:
            problems.append(
                f"reference row {row_id} is no longer in this run's mandatory "
                f"scope: the pinned expected {expected!r} describes nothing "
                f"(locator {locator})"
            )
            continue
        pinned_sha = str(locator.get("source_sha256") or "")
        now_sha = shas.get(str(locator.get("evidence_id") or ""))
        if pinned_sha and pinned_sha != now_sha:
            problems.append(
                f"reference row {row_id}: the source its locator pins now hashes "
                f"{now_sha or 'nothing'} instead of {pinned_sha} (locator {locator})"
            )
            continue
        displayed = (fresh.get("sides") or {}).get(role)
        if str(displayed) != str(expected):
            problems.append(
                f"reference row {row_id}: expected {expected!r} but this run "
                f"displays {displayed!r} for the {role!r} side (locator {locator})"
            )
    if problems:
        raise ReconcileError(problems)
    return {
        "status": "closed",
        "version": stored.get("version"),
        "rows": stored.get("rows") or [],
        "verified": len(stored.get("rows") or []),
    }


def approve_group(
    run_dir,
    group_id,
    reviewer,
    driver: str = "cli",
    row_ids=None,
    human_evidence: dict | None = None,
) -> dict:
    """The culvert_reconcile row over ONE group of rows (REC-02, D-04).

    The token hashes `group_payload(group_id, members)` — the SAME content shape
    `audit._current_hashes` and `op_pending` use — so editing any member
    stale-dates this group and no other, and only this group's rows are touched.
    `row_ids` deselects the rows the engineer did not keep: a deselected row stays
    in rows.json with its own status (still pending), leaves the group hash, and
    is re-selectable by a later call, so an unapproved member is never silently
    counted. Rows.json is rewritten only when a selection actually changed."""
    run_dir = Path(run_dir)
    group_id = str(group_id or "")
    if not group_id:
        raise ReconcileError(
            ["--group-id is required with --reconcile-approve (D-04)"]
        )
    payload = _load(rows_path(run_dir))
    rows = (payload or {}).get("rows") or []
    if not rows:
        raise ReconcileError(
            [
                "no reconciliation rows to approve: propose them first "
                "(kcs culvert --reconcile-propose; REC-02)"
            ]
        )
    selected = None if row_ids is None else {str(r) for r in row_ids}
    if selected is not None:
        unknown = sorted(selected - {str(r.get("row_id") or "") for r in rows})
        if unknown:
            raise ReconcileError(
                [
                    f"no reconciliation row named {u!r} in rows.json; a group "
                    "approval selects only rows that exist (D-04)"
                    for u in unknown
                ]
            )
    touched = False
    for row in rows:
        if str(row.get("group_id") or "") != group_id:
            continue
        kept = True if selected is None else str(row.get("row_id") or "") in selected
        if row.get("group_selected") is not kept:
            touched = True
        row["group_selected"] = kept
    members = group_slices(rows).get(group_id) or []
    if not members:
        raise ReconcileError(
            [
                f"group {group_id!r} has no selected row in rows.json; nothing "
                "to approve (D-04)"
            ]
        )
    if touched:
        _write_json_atomic(rows_path(run_dir), payload)
    content = group_payload(group_id, members)
    kept_ids = sorted(str(r.get("row_id") or "") for r in members)
    dropped = len([r for r in rows if str(r.get("group_id") or "") == group_id]) - len(
        members
    )
    token = {
        "group_id": group_id,
        "row_ids": kept_ids,
        "summary_hash": summary_hash(content),
        "approved": True,
        "gate": "culvert_reconcile",
        "reviewer": reviewer,
    }
    token.update(
        official_provenance(
            "culvert_reconcile",
            "culvert_reconcile_approve",
            (
                f"reconcile group {group_id} approved with {len(members)} row(s)"
                + (f"; {dropped} row(s) deselected and still pending" if dropped else "")
            ),
            content,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return token
