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

This module is NOT the earthwork nền balance (`kcs_core.reconcile`): it shares
that module's shape only — a named error list, Decimal(str) arithmetic and a
traceable row — and imports none of its operand semantics, AEA or report-cell
profile. Intermediate values stay full-precision Decimal and reach JSON as
strings; `difference` is the exact subtraction, never re-quantized (D-15).
"""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from kcs_core import pdfimg
from kcs_core.dossier import _write_json_atomic

#: The closed row vocabulary (REC-01): a state, never a quantity.
ROW_STATUS = ("ok", "pending", "mismatch", "conflict")

#: CUL-06/11-06: a commercial bar/pipe count is never a takeoff quantity.
_PURCHASE_ROLES = ("purchase_qty", "stock_qty", "order_qty")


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
    audit classifier so all three agree on the same content."""
    groups: dict[str, list[dict]] = {}
    for row in rows or []:
        group_id = str(row.get("group_id") or "")
        if group_id:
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


def _row(parts, cells: list[dict], lines: list[dict]) -> dict:
    material, component, unit, scope_ids = parts
    unresolved: list[str] = []
    conflict = False

    bvtc_value = None
    bvtc_source = None
    if not cells:
        unresolved.append(
            "BVTC side missing: no bound BVTC reading in run/culvert for this "
            "identity (REC-01)"
        )
    elif len({c["value"] for c in cells}) > 1:
        conflict = True
        group = next((c["conflict_group"] for c in cells if c["conflict_group"]), None)
        unresolved.append(
            "the bound BVTC readings of this identity disagree"
            + (f" (conflict_group {group})" if group else "")
            + "; the proposal never picks a winner (WR-04)"
        )
    else:
        winner = cells[0]
        bvtc_value = winner["value"]
        bvtc_source = winner["source"]
        if bvtc_value is None:
            unresolved.append(
                "BVTC side has no reading in the bound cell "
                f"({winner['source'].get('sheet')}!{winner['source'].get('address')}); "
                "a missing reading is never a 0 (D-16)"
            )
        elif winner.get("issue"):
            # Pitfall 4 / 11-REVIEW WR-08: the record says its own reading is
            # not clean, so the row is a decision item rather than a value.
            unresolved.append(
                f"the bound BVTC reading carries the issue {winner['issue']}; "
                "an unclean reading is never an approved value (D-16)"
            )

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


def propose_rows(run_dir) -> dict:
    """Propose one identity-keyed row per comparable line and write rows.json.

    Reads the persisted bound readings and takeoff/results.json only — no
    recompute, no geometry, no approval. A proposal appends no ledger row
    (D-11)."""
    run_dir = Path(run_dir)
    target = rows_path(run_dir)

    parts: dict[str, tuple] = {}
    by_bvtc: dict[str, list[dict]] = {}
    for cell in _bound_cells(run_dir):
        key = _identity(cell["material"], cell["component"], cell["unit"], cell["scope_ids"])
        parts.setdefault(key, (cell["material"], cell["component"], cell["unit"], cell["scope_ids"]))
        by_bvtc.setdefault(key, []).append(cell)
    by_takeoff: dict[str, list[dict]] = {}
    for line in _takeoff_lines(run_dir):
        key = _identity(line["material"], line["component"], line["unit"], line["scope_ids"])
        parts.setdefault(key, (line["material"], line["component"], line["unit"], line["scope_ids"]))
        by_takeoff.setdefault(key, []).append(line)

    rows = [
        _row(parts[key], by_bvtc.get(key) or [], by_takeoff.get(key) or [])
        for key in sorted(set(by_bvtc) | set(by_takeoff))
    ]
    payload = {"status": "proposed", "rows": rows}
    _write_json_atomic(target, payload)
    return payload
