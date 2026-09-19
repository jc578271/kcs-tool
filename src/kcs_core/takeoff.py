"""Phase 11 culvert takeoff (CUL-01..CUL-08, D-01..D-16).

One named-formula core over APPROVED operands: every formula parameter carries a
role bound to a token_valid culvert_operand field, never inferred from a field id
(D-01), and the named formulas are a closed registry (CUL-01). Quantities stay
full-precision Decimal and are serialized as JSON strings (D-13); a rounding rule
that is not a token_valid, engineer-approved per-unit/per-step row leaves the line
at ``preview_unrounded`` with the missing rule named and no final total (D-14).

Line status is a closed vocabulary (LINE_STATUS) and only ``ok`` lines reach a
total: ``missing_operand``, ``missing_mass``, ``conflict``, ``observed_out_of_scope``
and ``adjustment_note`` are states, never a 0 (CUL-05, CUL-08). This module never
imports GoldenProfile, compute_aea or ReconcileRow — they carry earthwork
semantics — and it never opens a source workbook: the survey reads persisted
evidence only (A6, T-11-10).
"""

import decimal
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

from kcs_core import culvert, pdfimg
from kcs_core.culvert import CulvertError
from kcs_core.profile import official_provenance, summary_hash, token_valid

#: Cached workbook totals are corroboration, never a formula (CUL-01, T-11-01).
FORMULAS = {
    "rect_lwh_n": (
        ("length", "width", "height", "member_count"),
        lambda a: a["length"] * a["width"] * a["height"] * a["member_count"],
    ),
    "tri_lwh_n": (
        ("length", "width", "height", "corner_count"),
        lambda a: a["length"] * a["width"] * a["height"] / Decimal(2) * a["corner_count"],
    ),
    "len_area": (("length", "area"), lambda a: a["length"] * a["area"]),
    "group_count": (("unit_volume", "count"), lambda a: a["unit_volume"] * a["count"]),
    "sum_parts": (("parts",), lambda a: sum(a["parts"], Decimal(0))),
    # CUL-04/D-05: the steel length of ONE mark in ONE component/variant — the
    # diameter and the mark are identity on the line, never a factor of it.
    "steel_len": (
        ("bar_count", "cutting_length", "member_count"),
        lambda a: a["bar_count"] * a["cutting_length"] * a["member_count"],
    ),
}

#: The result unit each formula produces; group_count and sum_parts inherit from
#: their operand/children. Never a module-wide rounding constant (D-13).
_FORMULA_UNITS = {
    "rect_lwh_n": "m3",
    "tri_lwh_n": "m3",
    "len_area": "m3",
    "group_count": "m3",
    "sum_parts": None,
    "steel_len": "m",
}

#: A formula that already counts inside itself; collapsing such a row into a
#: group_count parent would multiply the count twice (D-02 — group_count is the
#: only count multiplier).
_FORMULA_COUNT_ROLES = {
    "rect_lwh_n": "member_count",
    "tri_lwh_n": "corner_count",
    "steel_len": "member_count",
}

#: Formulas that roll other lines up and therefore can never be a group member.
_ROLLUP_FORMULAS = ("group_count", "sum_parts")

#: Statuses a bindings list may set on a line. A geometry line is never a status
#: and a status is never a quantity (CUL-08).
_CALLER_STATUS = ("proposed", "observed_out_of_scope", "adjustment_note")

#: The two listed states an exclusion may carry — a closed pair, never "ok".
_EXCLUSION_STATUS = ("observed_out_of_scope", "adjustment_note")

#: D-04: C25 đầu cống and C16 gia cố are TWO end-scoped items (thượng / hạ), each
#: with its own scope token — never one line x 2 and never a name-only match.
_END_SCOPED = (("C25", "headwall"), ("C16", "lining"))
_END_TOKENS = ("thuong", "ha")

#: D-10/T-11-06: a procurement or order quantity is a DIFFERENT quantity from the
#: takeoff — a commercial bar or pipe count never replaces the geometric one, so a
#: role carrying one refuses the whole proposal instead of being carried along.
#: (Deliberately worded without the source workbook's own rounding token: the
#: takeoff core must contain neither that function nor its name — CUL-04.)
_PURCHASE_ROLES = ("purchase_qty", "stock_qty", "order_qty")

#: Patch ops edit_lines accepts (D-15).
_EDIT_OPS = ("set_role", "set_formula", "set_note", "set_dot_ids", "drop")

LINE_STATUS = (
    "ok",
    "preview_unrounded",
    "missing_mass",
    "missing_operand",
    "conflict",
    "observed_out_of_scope",
    "adjustment_note",
)

#: D-07/D-12: the closed rule-table kinds. ``purchase`` is the fourth one (DOC-05):
#: it is the SAME `rules/{kind}.json` lifecycle — propose, approve, content-hash,
#: stale-date — never a second purchase store and never its own approve op. The
#: CLI ``--kind`` choices must list these same names in the same change.
RULE_KINDS = ("kgm", "conversion", "rounding", "purchase")

#: DOC-05/D-05: the closed set of purchase bases. ONE basis per rule row — bvtc
#: and takeoff are never summed into, or mixed within, one purchase quantity.
PURCHASE_BASES = ("bvtc", "takeoff")

_ADDRESS = re.compile(r"^([A-Z]+)(\d+)$")
#: D-07: a diameter token in a recorded cell is a LEAD (D16, Ø16, 16), never a
#: verified number and never a kg/m value by itself.
_DIAMETER = re.compile(r"^\s*(?:D|Ø|ø)?\s*(\d{1,2})\s*$", re.IGNORECASE)
_ROUNDING_UNIT_ALIASES = {
    "m3": "m3",
    "m³": "m3",
    "m2": "m2",
    "m²": "m2",
    "m": "m",
    "kg": "kg",
    "t": "t",
    "tấn": "tan",
    "tan": "tan",
}
_HEADER_LOOKUP_ROWS = 5


class TakeoffError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _dec(value) -> Decimal:
    """Decimal(str) only — never Decimal(float) and never builtin round() (T-11-09)."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _load(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, payload) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


def _valid_id(value, label: str) -> str:
    """A scope id / rule kind is a filename component: path separators and
    traversal are refused before any path is built (T-11-03)."""
    text = str(value or "")
    if not pdfimg._valid_section_name(text):
        raise TakeoffError(
            [
                f"invalid {label} {text!r}: path separators and '.'/'..' are "
                "refused before any path under run/culvert/ (T-11-03)"
            ]
        )
    return text


def _artifact(run_dir: Path, sub: str, name: str) -> Path:
    path = Path(run_dir) / "culvert" / sub / name
    pdfimg.require_run_artifact(run_dir, path)
    return path


def lines_path(run_dir) -> Path:
    return _artifact(run_dir, "takeoff", "lines.json")


def results_path(run_dir) -> Path:
    return _artifact(run_dir, "takeoff", "results.json")


def rule_path(run_dir, kind) -> Path:
    return _artifact(run_dir, "rules", f"{_valid_id(kind, 'rule kind')}.json")


def exclusions_path(run_dir) -> Path:
    return _artifact(run_dir, "takeoff", "exclusions.json")


def _approval_rows(run_dir: Path) -> list[dict]:
    return _load(Path(run_dir) / "approvals.json") or []


# ---------------------------------------------------------------------------
# operand resolution (RESEARCH Pattern 1 — reuse the Phase 09 eligibility chain)
# ---------------------------------------------------------------------------


def _field_raw(record: dict, kind: str, field_id: str):
    """The normalized Decimal string of one field of one evidence record."""
    if kind == "grid":
        for cell in record.get("cells") or []:
            if str(cell.get("id") or "") == field_id:
                return cell.get("value")
        return None
    return record.get("value")


def _field_locator(record: dict, kind: str, field_id: str):
    if kind == "grid":
        for cell in record.get("cells") or []:
            if str(cell.get("id") or "") == field_id:
                return cell.get("locator")
        return None
    return record.get("locator")


def resolve_operand(run_dir, ref, role=None) -> dict:
    """One formula parameter, or a named missing/conflict state — never a guess.

    The chain is: the evidence record resolves from the run's stores, the field is
    extract-confirmed, a token_valid culvert_operand row covers it over TODAY's
    evidence/convention content, and the record's conflict_group does not
    disagree. ``role`` comes from the caller's binding key — a field id never
    implies a role (D-01)."""
    run_dir = Path(run_dir)
    role = str(role if role is not None else (ref or {}).get("role") or "")
    eid = str((ref or {}).get("evidence_id") or "")
    fid = str((ref or {}).get("field_id") or "")
    out = {
        "role": role,
        "evidence_id": eid,
        "field_id": fid,
        "unit": (ref or {}).get("unit"),
    }
    if not eid or not fid:
        return {
            **out,
            "state": "missing_operand",
            "reason": "binding names no evidence_id/field_id (D-01)",
        }
    try:
        record, kind, _path = culvert.load_evidence(run_dir, eid)
    except CulvertError as e:
        return {**out, "state": "missing_operand", "reason": "; ".join(e.errors)}
    if fid not in culvert.extract_confirmed_fields(run_dir, eid, record):
        return {
            **out,
            "state": "not_extract_confirmed",
            "reason": f"field {fid} is not extract-confirmed (D-14)",
        }
    try:
        # field_ids omitted re-reads the STORED licensed list, so the view hashed
        # here is the same recompute audit._current_hashes uses (D-14). A
        # one-field rebuild of the bound field would never match a multi-field
        # token (CR-01), and taking the stored list without the membership test
        # below would let any extract-confirmed field through instead.
        view = culvert.operand_view(run_dir, eid)
    except (CulvertError, pdfimg.PdfImgError) as e:
        return {
            **out,
            "state": "operand_not_approved",
            "reason": "; ".join(getattr(e, "errors", None) or [str(e)]),
        }
    if fid not in set(view.get("field_ids") or []):
        return {
            **out,
            "state": "operand_not_approved",
            "reason": (
                f"field {fid} is not on the culvert_operand license for {eid} "
                f"({', '.join(view.get('field_ids') or []) or 'none'}) (D-14)"
            ),
        }
    if not any(
        row.get("gate") == "culvert_operand"
        and str(row.get("evidence_id") or "") == eid
        and fid in {str(f) for f in (row.get("field_ids") or [])}
        and token_valid(row, view)
        for row in _approval_rows(run_dir)
    ):
        return {
            **out,
            "state": "operand_not_approved",
            "reason": f"no token_valid culvert_operand row covers {eid} field {fid} (D-14)",
        }
    group = record.get("conflict_group")
    if group:
        state = culvert.conflict_state(run_dir, str(group))
        if state["disagrees"]:
            return {
                **out,
                "state": "conflict",
                "reason": "; ".join(state["reasons"]),
            }
    raw = _field_raw(record, kind, fid)
    if raw in (None, ""):
        return {
            **out,
            "state": "missing_operand",
            "reason": f"field {fid} carries no numeric value (CUL-05: no silent 0)",
        }
    return {
        **out,
        "state": "ok",
        "value": str(_dec(raw)),
        "locator": _field_locator(record, kind, fid),
    }


# ---------------------------------------------------------------------------
# line proposal (D-01/D-02 — a proposal never approves anything)
# ---------------------------------------------------------------------------


def propose_lines(run_dir, bindings) -> dict:
    """Write run/culvert/takeoff/lines.json from a JSON list of line groups.

    Every group names one of the five FORMULAS and one binding per parameter role
    ({evidence_id, field_id, unit}). Everything is validated first — an unknown
    formula or a traversal-shaped scope_id refuses the whole list and nothing is
    written. No ledger row is appended: a proposal is not an approval (D-11).

    Rows that share the D-02 đốt identity collapse into ONE ``group_count`` line
    (one member volume x the counted mã in ``dot_ids``); the display name is not
    part of the identity, so a shared name alone never merges and a differing
    operand source always splits. A row listed in another group's ``parts`` is
    marked ``rollup: part`` so it never reaches a material total a second time
    (D-03). Each group starts status ``proposed``; the computed LINE_STATUS lands
    in results.json."""
    run_dir = Path(run_dir)
    if not isinstance(bindings, list) or not bindings:
        raise TakeoffError(
            ["bindings must be a non-empty JSON list of line groups (CUL-01, D-01)"]
        )
    errors: list[str] = []
    groups: list[dict] = []
    seen: set[str] = set()
    for raw in bindings:
        if not isinstance(raw, dict):
            errors.append("each binding must be a JSON object (D-01)")
            continue
        scope_id = str(raw.get("scope_id") or "")
        if not pdfimg._valid_section_name(scope_id):
            errors.append(
                f"invalid scope_id {scope_id!r}: path separators and '.'/'..' are "
                "refused before any write under takeoff/ (T-11-03)"
            )
            continue
        if scope_id in seen:
            errors.append(f"duplicate scope_id {scope_id}")
            continue
        seen.add(scope_id)
        formula = str(raw.get("formula") or "")
        if formula not in FORMULAS:
            errors.append(
                f"unknown formula {formula!r}; named formulas: "
                + ", ".join(sorted(FORMULAS))
                + " (CUL-01: a cached workbook total is never the formula)"
            )
            continue
        status = str(raw.get("status") or "proposed")
        if status not in _CALLER_STATUS:
            errors.append(
                f"status {status!r} is not settable from bindings; allowed: "
                + ", ".join(_CALLER_STATUS)
                + " (CUL-08: a status is a state, never a computed quantity)"
            )
            continue
        material = str(raw.get("material") or "")
        component = str(raw.get("component") or "")
        end = str(raw.get("end") or "")
        if (material, component) in _END_SCOPED:
            # D-04: an end-scoped item names its own end; a name is never enough
            if end not in _END_TOKENS:
                errors.append(
                    f"{scope_id} ({material} {component}) needs end "
                    + "|".join(_END_TOKENS)
                    + ": thượng lưu and hạ lưu are two items, never one line x 2 "
                    "(CUL-02, D-04)"
                )
                continue
            if end not in scope_id.split("-"):
                errors.append(
                    f"{scope_id} must carry its end token {end!r} in the scope_id, "
                    "so the end a quantity belongs to is never a label alone "
                    "(CUL-02, D-04)"
                )
                continue
        roles = raw.get("roles") if isinstance(raw.get("roles"), dict) else {}
        procured = sorted(name for name in roles if name in _PURCHASE_ROLES)
        if procured:
            errors.append(
                f"{scope_id}: role(s) "
                + ", ".join(procured)
                + " are a procurement/order quantity, never a takeoff formula: the "
                "takeoff quantity is geometric, so a count of commercial bars or "
                "pipes is refused rather than carried (CUL-06, D-10, T-11-06)"
            )
            continue
        # D-09/D-10: a joint type and a quy cách are IDENTITY — a different
        # makeup or a different commercial spec is a different line, and the
        # joints that make up the group are listed by their own ids.
        # D-11: a catalog x count group carries its unit on the unit_volume
        # operand; the source unit is copied verbatim, never re-derived from the
        # formula name.
        unit_ref = roles.get("unit_volume")
        unit = str(unit_ref.get("unit") or "") if isinstance(unit_ref, dict) else ""
        group = {
            "scope_id": scope_id,
            "material": material,
            "component": component,
            "end": raw.get("end"),
            # D-05: the steel mark and its diameter are IDENTITY — the line
            # says which ký hiệu in which cấu kiện this length belongs to.
            # They are never FORMULAS roles and never multiply anything.
            "mark": str(raw.get("mark") or ""),
            "diameter": str(raw.get("diameter") or ""),
            "joint_type": str(raw.get("joint_type") or ""),
            "quy_cach": str(raw.get("quy_cach") or ""),
            "dot_ids": [str(d) for d in (raw.get("dot_ids") or [])],
            "member_ids": [str(m) for m in (raw.get("member_ids") or [])],
            "formula": formula,
            "roles": {str(k): dict(v) for k, v in roles.items()},
            "parts": [str(p) for p in (raw.get("parts") or [])],
            "note": str(raw.get("note") or ""),
            "locator": raw.get("locator"),
            "status": status,
        }
        if unit:
            group["unit"] = unit
        groups.append(group)
    if errors:
        raise TakeoffError(errors)
    groups = _collapse_groups(groups)
    # a part named by another group is a rollup detail, never its own total (D-03)
    by_scope = {g["scope_id"]: g for g in groups}
    for group in groups:
        for part in group["parts"]:
            if part in by_scope:
                by_scope[part]["rollup"] = "part"
    payload = {"groups": groups, "status": "proposed"}
    _write(lines_path(run_dir), payload)
    return payload


def _collapse_key(group: dict) -> str:
    """The D-02 đốt identity: material, component, end, mark, diameter, joint
    type, quy cách, the named formula and the operand SOURCE of every role (never
    a re-resolved number, never the display name). Two rows reading different
    sources are never the same đốt; two steel marks or diameters are never one
    line either (D-05/D-06), and two quy cách of one diameter are two lines
    (D-10)."""
    return json.dumps(
        [
            group.get("material"),
            group.get("component"),
            group.get("end"),
            group.get("mark"),
            group.get("diameter"),
            group.get("joint_type"),
            group.get("quy_cach"),
            group.get("formula"),
            sorted(
                (role, json.dumps(ref, sort_keys=True, ensure_ascii=False))
                for role, ref in (group.get("roles") or {}).items()
            ),
        ],
        ensure_ascii=False,
    )


def _collapse_blocker(group: dict) -> str | None:
    """Why this row cannot be a collapsed group member, or None when it can."""
    formula = str(group.get("formula") or "")
    if formula in _ROLLUP_FORMULAS:
        return f"formula {formula} is itself a rollup"
    count_role = _FORMULA_COUNT_ROLES.get(formula)
    if count_role:
        return f"formula {formula} already carries the count role {count_role}"
    if not group.get("dot_ids"):
        return "it names no đốt mã, so the collapsed count cannot be verified"
    return None


def _collapse_groups(groups: list[dict]) -> list[dict]:
    """Collapse rows sharing the D-02 identity into one group_count line.

    The survivor keeps the first row's scope_id and every counted mã (D-02: the
    per-đốt identity stays inspectable in ``dot_ids`` and ``collapsed_from``).
    A pair that cannot be collapsed honestly — a formula that already counts, or a
    row with no mã — refuses the whole proposal instead of producing a second
    implicit count (T-11-01)."""
    order: list[str] = []
    members: dict[str, list[dict]] = {}
    for group in groups:
        key = _collapse_key(group)
        if key not in members:
            members[key] = []
            order.append(key)
        members[key].append(group)
    out: list[dict] = []
    errors: list[str] = []
    for key in order:
        rows = members[key]
        if len(rows) == 1:
            out.append(rows[0])
            continue
        blockers = [b for b in (_collapse_blocker(r) for r in rows) if b]
        if blockers:
            errors.append(
                f"{', '.join(r['scope_id'] for r in rows)} share one đốt identity "
                f"but {blockers[0]}: group_count is the only count multiplier "
                "(CUL-01, D-02)"
            )
            continue
        survivor = dict(rows[0])
        # a repeated mã is the same đốt, so it is counted once (D-02)
        survivor["dot_ids"] = list(dict.fromkeys(d for r in rows for d in r["dot_ids"]))
        survivor["member_formula"] = survivor["formula"]
        survivor["formula"] = "group_count"
        survivor["collapsed_from"] = [r["scope_id"] for r in rows]
        out.append(survivor)
    if errors:
        raise TakeoffError(errors)
    return out


def propose_exclusions(run_dir, items) -> dict:
    """Write run/culvert/takeoff/exclusions.json: the identities observed in the
    dossier that are NOT culvert geometry — vữa M100, móng giật cấp C25, a foreign
    identity, or a workbook adjustment literal (CUL-08, D-16).

    Every item is validated FIRST: a non-empty identity, a status from the closed
    pair and a source locator. Only {identity, status, locator, note} is stored, so
    an exclusion can never carry a quantity and is never a computed 0. The list is
    proposed, never approved (D-11); compute reads it and omits the listed
    identities from every total."""
    run_dir = Path(run_dir)
    if not isinstance(items, list) or not items:
        raise TakeoffError(
            [
                "items must be a non-empty JSON list of {identity, status, "
                "locator, note} (CUL-08)"
            ]
        )
    errors: list[str] = []
    listed: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            errors.append("each exclusion item must be a JSON object (CUL-08)")
            continue
        identity = str(item.get("identity") or "")
        if not identity:
            errors.append("each exclusion item needs a non-empty identity (CUL-08)")
        status = str(item.get("status") or "")
        if status not in _EXCLUSION_STATUS:
            errors.append(
                f"exclusion {identity or '?'}: status must be one of "
                + ", ".join(_EXCLUSION_STATUS)
                + f", not {status!r} — an exclusion is a listed state, never a "
                "quantity (CUL-08)"
            )
        if not item.get("locator"):
            errors.append(
                f"exclusion {identity or '?'} needs a source locator: an "
                "out-of-scope item is never listed without its source (CUL-08, D-16)"
            )
        if identity and status in _EXCLUSION_STATUS and item.get("locator"):
            listed.append(
                {
                    "identity": identity,
                    "status": status,
                    "locator": item.get("locator"),
                    "note": str(item.get("note") or ""),
                }
            )
    if errors:
        raise TakeoffError(errors)
    payload = {"items": listed, "status": "proposed"}
    _write(exclusions_path(run_dir), payload)
    return payload


def _exclusions(run_dir: Path) -> dict[str, dict]:
    """The listed identities of this run, by identity, if any."""
    stored = _load(exclusions_path(run_dir)) or {}
    return {
        str(item.get("identity")): item
        for item in stored.get("items") or []
        if isinstance(item, dict) and item.get("identity")
    }


def edit_lines(run_dir, patches) -> dict:
    """D-15 batch edit on the persisted takeoff line groups.

    Every patch {scope_id, op, payload} is validated FIRST against the stored
    groups — an unknown scope_id or op refuses the WHOLE list and nothing is
    written — then lines.json is rewritten with one before/after entry per patch
    (MAP-06: a changed group no longer matches its culvert_takeoff token). No
    ledger row is appended: an edit is not an approval (D-11). ``drop`` removes
    the group from the proposal; the other ops rewrite one field of one group."""
    run_dir = Path(run_dir)
    if not isinstance(patches, list) or not patches:
        raise TakeoffError(
            [
                "patches must be a non-empty JSON list of {scope_id, op, payload} "
                "with op one of " + ", ".join(_EDIT_OPS) + " (D-15)"
            ]
        )
    stored = _load(lines_path(run_dir))
    groups = (stored or {}).get("groups") or []
    if not groups:
        raise TakeoffError(["no takeoff line groups to edit: propose them first (D-01)"])
    targets = {str(g.get("scope_id") or ""): g for g in groups}
    errors: list[str] = []
    dropped: set[str] = set()
    for patch in patches:
        if not isinstance(patch, dict):
            errors.append("each patch must be a JSON object (D-15)")
            continue
        op = str(patch.get("op") or "")
        if op not in _EDIT_OPS:
            errors.append(
                f"unknown op {op!r}; ops: " + ", ".join(_EDIT_OPS) + " (D-15)"
            )
            continue
        scope_id = str(patch.get("scope_id") or "")
        if scope_id in dropped:
            errors.append(f"scope_id {scope_id!r} is dropped by an earlier patch (D-15)")
            continue
        if scope_id not in targets:
            errors.append(
                f"unknown scope_id {scope_id!r}; known: "
                + (", ".join(sorted(k for k in targets if k)) or "none")
                + " (D-15)"
            )
            continue
        payload = patch.get("payload")
        if op == "set_role":
            if not isinstance(payload, dict) or not payload.get("role") or not (
                payload.get("evidence_id") and payload.get("field_id")
            ):
                errors.append(
                    f"set_role on {scope_id} needs payload "
                    "{role, evidence_id, field_id, unit} (D-01)"
                )
        elif op == "set_formula" and str(payload or "") not in FORMULAS:
            errors.append(
                f"set_formula on {scope_id}: unknown formula {payload!r}; named "
                "formulas: " + ", ".join(sorted(FORMULAS)) + " (CUL-01)"
            )
        elif op == "set_dot_ids" and not isinstance(payload, list):
            errors.append(f"set_dot_ids on {scope_id} needs a JSON list of đốt mã (D-02)")
        if op == "drop":
            dropped.add(scope_id)
    if errors:
        raise TakeoffError(errors)
    preview: list[dict] = []
    for patch in patches:
        op = str(patch["op"])
        scope_id = str(patch["scope_id"])
        target = targets[scope_id]
        payload = patch.get("payload")
        before = json.loads(json.dumps(target, ensure_ascii=False))
        if op == "set_role":
            target["roles"][str(payload["role"])] = {
                key: payload.get(key) for key in ("evidence_id", "field_id", "unit")
            }
        elif op == "set_formula":
            target["formula"] = str(payload)
        elif op == "set_note":
            target["note"] = str(payload or "")
        elif op == "set_dot_ids":
            target["dot_ids"] = [str(d) for d in payload]
        else:  # drop
            groups.remove(target)
            targets.pop(scope_id, None)
        preview.append(
            {
                "scope_id": scope_id,
                "op": op,
                "before": before,
                "after": None if op == "drop" else dict(target),
            }
        )
    payload_out = {"groups": groups, "status": "proposed"}
    _write(lines_path(run_dir), payload_out)
    return {
        "preview": preview,
        "new_hash": summary_hash(payload_out),
        "artifact": str(lines_path(run_dir)),
    }


# ---------------------------------------------------------------------------
# rounding survey + rule tables (D-13)
# ---------------------------------------------------------------------------


def _header_unit(cells: list[dict], cell: dict) -> str:
    """The unit an adjacent header raw already names (m3/m2/m/kg/t/tan), else
    unknown — a header is a candidate source, never an approval (D-13)."""
    match = _ADDRESS.match(str(cell.get("address") or ""))
    if not match:
        return "unknown"
    col, row = match.group(1), int(match.group(2))
    by_address = {str(c.get("address") or ""): c for c in cells}
    for candidate_row in range(row - 1, max(row - 1 - _HEADER_LOOKUP_ROWS, 0), -1):
        above = by_address.get(f"{col}{candidate_row}")
        if not above:
            continue
        token = str(above.get("raw") or "").strip().casefold()
        if token in _ROUNDING_UNIT_ALIASES:
            return _ROUNDING_UNIT_ALIASES[token]
    return "unknown"


def discover_rounding(run_dir) -> list[dict]:
    """Survey the PERSISTED evidence store for rounding candidates (D-13, A6).

    One candidate per recorded cell of run/culvert/xlsx/*.json: ``unit`` from an
    adjacent header raw, ``step`` total when the formula text contains SUM or
    SUBTOTAL (else line), ``basis`` naming the sheet/address/number_format with the
    format explicitly marked display-only, and raw examples. No ``places`` and no
    ``mode`` key is ever emitted — the cell format proves nothing about the
    rounding, and conflicting formats for one (unit, step) keep both candidates
    rather than picking a winner. No workbook is opened here (T-11-10)."""
    run_dir = Path(run_dir)
    xlsx_dir = run_dir / "culvert" / "xlsx"
    if not xlsx_dir.is_dir():
        return []
    candidates: list[dict] = []
    for path in sorted(xlsx_dir.glob("*.json")):
        pdfimg.require_run_artifact(run_dir, path)
        payload = _load(path) or {}
        cells = [c for c in payload.get("cells") or [] if isinstance(c, dict)]
        for cell in cells:
            formula = cell.get("formula")
            cached = cell.get("cached")
            raw_value = cached if cached not in (None, "") else cell.get("value")
            if formula is None and raw_value in (None, ""):
                continue  # a label/header row carries no quantity to round
            number_format = cell.get("number_format")
            text = str(formula or "").upper()
            step = "total" if ("SUM" in text or "SUBTOTAL" in text) else "line"
            if number_format is None:
                note = (
                    "cell number_format was not recorded; the formula/cached value "
                    "still feeds the example, and a format never selects places or "
                    "mode (D-13)"
                )
            else:
                note = (
                    f"cell number_format observed as {number_format} - display only, "
                    "it proves nothing about the rounding place, mode or summation "
                    "order; the engineer decides (D-13)"
                )
            candidates.append(
                {
                    "unit": _header_unit(cells, cell),
                    "step": step,
                    "basis": {
                        "sheet": cell.get("sheet"),
                        "address": cell.get("address"),
                        "number_format": number_format,
                        "note": note,
                    },
                    "examples": (
                        [] if raw_value in (None, "") else [{"raw": str(raw_value)}]
                    ),
                }
            )
    return candidates


def _purchase_candidate(binding: dict, raw, record: dict, locator: dict) -> dict:
    """One surveyed purchase candidate (DOC-05, D-07).

    Only what the RECORD itself already names is carried: its material/unit
    binding, the spec it recorded and its locator. Every decision the engineer
    has not made is JSON ``null``, because the survey has no ground for any of
    them (D-07). The decision field NAMES come from the reader that consumes
    them, so the proposal's row shape and `compute_purchase` cannot drift apart;
    the import is function-local because `culvert_reconcile` already imports this
    module at load time."""
    from kcs_core.culvert_reconcile import PURCHASE_DECISION_FIELDS

    digest = hashlib.sha256(
        json.dumps(locator, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "rule_id": f"pur-{digest[:8]}",
        "material": binding.get("material"),
        "spec": record.get("spec") or record.get("quy_cach"),
        "unit": binding.get("unit"),
        **dict.fromkeys(PURCHASE_DECISION_FIELDS),
        "source": locator,
        "examples": [] if raw in (None, "") else [{"raw": str(raw)}],
        "note": (
            "surveyed from the persisted run evidence only: no basis, no loss "
            "allowance, no commercial bar/pipe length and no rounding mode was "
            "invented, and the engineer decides each one (DOC-05, D-07)"
        ),
    }


def discover_purchase(run_dir) -> list[dict]:
    """Survey the PERSISTED run evidence for purchase candidates (DOC-05, D-07).

    One candidate per quantity record ALREADY in the run — a run/culvert/xlsx
    cell, a run/culvert/grids cell or a run/culvert/proposals field — each with
    its own source locator. The engineer's own documents are never opened here
    (T-11-10) and no document is added to the run: what the run recorded is what
    this walk sees. A candidate grounds NO decision: a default 0 % loss
    allowance, a default commercial bar length and a default ROUND_UP are exactly
    what D-07 forbids, so an empty survey returns [] and leaves the checkpoint to
    ask."""
    run_dir = Path(run_dir)
    candidates: list[dict] = []
    for sub, kind in (("xlsx", "xlsx_cell"), ("grids", "pdf_grid")):
        directory = run_dir / "culvert" / sub
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            payload = _load(path) or {}
            sheet = payload.get("sheet")
            grid_id = str(payload.get("grid_id") or path.stem) if sub == "grids" else None
            for cell in payload.get("cells") or []:
                if not isinstance(cell, dict):
                    continue
                cached = cell.get("cached")
                raw = cached if cached not in (None, "") else cell.get("value")
                if cell.get("formula") is None and raw in (None, ""):
                    continue  # a label/header row carries no quantity to order
                binding = cell.get("binding")
                locator_rect = cell.get("locator") or {}
                candidates.append(
                    _purchase_candidate(
                        binding if isinstance(binding, dict) else {},
                        raw,
                        cell,
                        {
                            "kind": kind,
                            "sheet": sheet if kind == "xlsx_cell" else None,
                            "address": cell.get("address") if kind == "xlsx_cell" else None,
                            "page": locator_rect.get("page") if kind != "xlsx_cell" else None,
                            "rect": locator_rect.get("bbox") if kind != "xlsx_cell" else None,
                            "grid_id": grid_id,
                            "cell_id": cell.get("id"),
                            "source_sha256": payload.get("sha256"),
                        },
                    )
                )
    proposals = run_dir / "culvert" / "proposals"
    if proposals.is_dir():
        for path in sorted(proposals.glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            data = _load(path) or {}
            raw = data.get("value") if data.get("value") not in (None, "") else data.get("raw")
            if raw in (None, ""):
                continue  # a recorded field with no reading orders nothing
            binding = data.get("binding")
            locator = data.get("locator") or {}
            candidates.append(
                _purchase_candidate(
                    binding if isinstance(binding, dict) else {},
                    raw,
                    data,
                    {
                        "kind": "pdf_field",
                        "page": locator.get("page") or data.get("page"),
                        "rect": locator.get("bbox") or data.get("bbox"),
                        "evidence_id": data.get("evidence_id") or path.stem,
                        "source_sha256": data.get("sha256"),
                    },
                )
            )
    return candidates


def _purchase_rule_errors(payload: dict) -> list[str]:
    """D-05: a purchase rule row that IS grounded names exactly ONE basis.

    ``bvtc`` and ``takeoff`` are the only two; a mixed or unknown basis is
    refused rather than carried, because one purchase row is never two bases. A
    row whose basis is simply not stated yet is left alone — D-07 says a missing
    ground stays missing, so compute leaves that row pending and names the
    field instead of the table refusing the engineer's unfinished survey."""
    errors: list[str] = []
    for row in payload.get("rules") or []:
        if not isinstance(row, dict):
            continue
        basis = row.get("basis")
        if basis is None or str(basis) in PURCHASE_BASES:
            continue
        errors.append(
            f"purchase rule {row.get('rule_id') or row.get('material')!r} names basis "
            f"{basis!r}; the only bases are " + ", ".join(PURCHASE_BASES) +
            " — one row is one basis, never mixed (D-05)"
        )
    return errors


def _next_version(run_dir: Path, kind: str) -> str:
    stored = _load(rule_path(run_dir, kind)) or {}
    current = str(stored.get("version") or "")
    match = re.match(r"^proposed-(\d+)$", current)
    return f"proposed-{int(match.group(1)) + 1 if match else 1}"


def propose_rule(run_dir, kind, rules=None) -> dict:
    """Write run/culvert/rules/{kind}.json as a PROPOSAL (D-07, D-12, D-13).

    ``kind`` is one of RULE_KINDS. For kind ``rounding`` or ``purchase`` with no
    caller rules the D-13/D-07 survey runs and its candidate rows ARE the
    proposal — an empty survey writes rules [] and leaves the checkpoint to ask
    rather than inventing places, modes, a basis, a loss allowance or a
    commercial bar length. A caller-supplied rules list is an override and is
    persisted as given. No ledger row is appended."""
    run_dir = Path(run_dir)
    kind = _valid_id(kind, "rule kind")
    if kind not in RULE_KINDS:
        raise TakeoffError(
            [f"unknown rule kind {kind!r}; kinds: " + ", ".join(RULE_KINDS) + " (D-13)"]
        )
    if rules is not None and not isinstance(rules, list):
        raise TakeoffError([f"--rules for kind {kind} must be a JSON list (D-13)"])
    if rules is None and kind in ("rounding", "purchase"):
        candidates = (
            discover_rounding(run_dir) if kind == "rounding" else discover_purchase(run_dir)
        )
        rules_out = candidates
        if kind == "rounding":
            source_locators = [
                {"sheet": c["basis"]["sheet"], "address": c["basis"]["address"]}
                for c in candidates
            ]
            basis_note = (
                "D-13 survey of the persisted evidence store: unit/step candidates "
                "with a display-only number_format basis, no places and no mode "
                "selected"
            )
        else:
            source_locators = [c["source"] for c in candidates]
            basis_note = (
                "D-07 survey of the persisted run evidence: material/spec/unit "
                "candidates with their own locators and NO decision grounded — no "
                "basis, no loss allowance, no commercial bar length and no rounding "
                "mode selected (the engineer decides)"
            )
        basis = {"note": basis_note, "candidate_count": len(candidates)}
        examples = [e for c in candidates for e in c["examples"]]
    else:
        rules_out = list(rules or [])
        source_locators = []
        basis = {
            "note": (
                "caller-supplied rules override (D-13/D-07); each row carries its "
                "own basis and examples"
            )
        }
        examples = [e for r in rules_out if isinstance(r, dict) for e in (r.get("examples") or [])]
    payload = {
        "kind": kind,
        "version": _next_version(run_dir, kind),
        "source_locators": source_locators,
        "rules": rules_out,
        "basis": basis,
        "examples": examples,
        "status": "proposed",
    }
    _write(rule_path(run_dir, kind), payload)
    return payload


def _diameter_token(value) -> str:
    """The digits of a diameter token (D16, Ø16, 16) — or "" when the cell is
    not a diameter at all. The token is identity: it selects a table row and
    never multiplies anything (CUL-05, D-05)."""
    match = _DIAMETER.match(str(value if value is not None else ""))
    return match.group(1) if match else ""


def _kgm_neighbour(by_address: dict[str, dict], cell: dict) -> dict | None:
    """The numeric cell in the SAME ROW as the diameter token: the column to the
    right, else the column to the left. Same-row adjacency only — a value three
    rows down is a different pair (D-07)."""
    match = _ADDRESS.match(str(cell.get("address") or ""))
    if not match:
        return None
    col, row = match.group(1), match.group(2)
    index = _column_index(col)
    for candidate in (index + 1, index - 1):
        if candidate < 1:
            continue
        neighbour = by_address.get(f"{_column_name(candidate)}{row}")
        if neighbour is None:
            continue
        raw = neighbour.get("value")
        if raw not in (None, ""):
            try:
                return {**neighbour, "_value": str(_dec(raw))}
            except (ArithmeticError, ValueError):
                continue
    return None


def _column_index(col: str) -> int:
    index = 0
    for char in col:
        index = index * 26 + (ord(char) - ord("A") + 1)
    return index


def _column_name(index: int) -> str:
    name = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        name = chr(ord("A") + remainder) + name
    return name


def discover_kgm(run_dir) -> dict:
    """D-07: find the diameter→kg/m table inside the engineer's document set.

    The scan reads the PERSISTED cell records of ``run/culvert/xlsx/*.json`` only
    and pairs a cell whose raw is a diameter token with the numeric cell beside it
    in the same row. It writes ``rules/kgm.json`` as a PROPOSAL with the source
    locator of every paired cell: a table sitting in the dossier is never an
    approval, no standard/web table or theoretical weight is substituted, and an
    empty scan writes ``rules: []`` rather than inventing a row. Two kg/m values
    for one diameter stay two rows with a conflict note — the engineer picks one.
    No workbook is opened here (A6, T-11-10)."""
    run_dir = Path(run_dir)
    xlsx_dir = run_dir / "culvert" / "xlsx"
    rules: list[dict] = []
    source_locators: list[dict] = []
    if xlsx_dir.is_dir():
        for path in sorted(xlsx_dir.glob("*.json")):
            pdfimg.require_run_artifact(run_dir, path)
            payload = _load(path) or {}
            sha = str(payload.get("sha256") or "")
            cells = [c for c in payload.get("cells") or [] if isinstance(c, dict)]
            by_address = {str(c.get("address") or ""): c for c in cells}
            for cell in cells:
                diameter = _diameter_token(cell.get("raw"))
                if not diameter:
                    continue
                kg_cell = _kgm_neighbour(by_address, cell)
                if kg_cell is None:
                    continue
                sheet = str(cell.get("sheet") or payload.get("sheet") or "")
                address = str(kg_cell.get("address") or "")
                rules.append(
                    {
                        "diameter": diameter,
                        "kg_per_m": kg_cell["_value"],
                        "locator": {
                            "sheet": sheet,
                            "address": address,
                            "diameter_address": str(cell.get("address") or ""),
                        },
                    }
                )
                source_locators.append(
                    {"sheet": sheet, "address": address, "file_sha": sha}
                )
    by_diameter: dict[str, set[str]] = {}
    for row in rules:
        by_diameter.setdefault(row["diameter"], set()).add(row["kg_per_m"])
    conflicts = [
        {
            "diameter": diameter,
            "kg_per_m": sorted(values),
            "note": (
                "two kg/m values for one diameter are kept as separate rows; the "
                "engineer picks one, no winner is chosen here (D-07, D-12)"
            ),
        }
        for diameter, values in sorted(by_diameter.items())
        if len(values) > 1
    ]
    payload = {
        "kind": "kgm",
        "version": _next_version(run_dir, "kgm"),
        "source_locators": source_locators,
        "rules": rules,
        "conflicts": conflicts,
        "basis": {
            "note": (
                "D-07 discovery over the persisted evidence store: diameter/kg-per-"
                "metre pairs read from run/culvert/xlsx/*.json cell records only. A "
                "table in the dossier is a candidate, never an approval, and no "
                "standard or theoretical weight is substituted"
            ),
            "candidate_count": len(rules),
        },
        "examples": [
            {"diameter": row["diameter"], "kg_per_m": row["kg_per_m"]} for row in rules
        ],
        "status": "proposed",
    }
    _write(rule_path(run_dir, "kgm"), payload)
    return payload


def _token_valid_rule(run_dir: Path, kind: str) -> bool:
    payload = _load(rule_path(run_dir, kind))
    if not payload:
        return False
    return any(
        row.get("gate") == "culvert_rule"
        and str(row.get("kind") or "") == kind
        and token_valid(row, payload)
        for row in _approval_rows(run_dir)
    )


def _rounding_rows(run_dir: Path) -> list[dict] | None:
    """The token_valid rounding rows usable for display, or None while the rule
    is still pending. A row without places/mode is a candidate, not a rule."""
    if not _token_valid_rule(run_dir, "rounding"):
        return None
    payload = _load(rule_path(run_dir, "rounding")) or {}
    return [
        row
        for row in payload.get("rules") or []
        if isinstance(row, dict) and row.get("places") is not None and row.get("mode")
    ]


def _kgm_rows(run_dir: Path) -> list[dict] | None:
    """The token_valid kg/m rows of this run, or None while the table is missing
    or unapproved — a discovered table is not usable until the engineer approves
    it (CUL-05, D-07)."""
    if not _token_valid_rule(run_dir, "kgm"):
        return None
    payload = _load(rule_path(run_dir, "kgm")) or {}
    return [row for row in payload.get("rules") or [] if isinstance(row, dict)]


def _conversion_rows(run_dir: Path) -> list[dict] | None:
    """The token_valid unit-conversion rows of this run, or None while the table is
    missing or still unapproved: no factor is applied before the engineer approves
    the row and its applies_to list (CUL-06, D-11, D-12)."""
    if not _token_valid_rule(run_dir, "conversion"):
        return None
    payload = _load(rule_path(run_dir, "conversion")) or {}
    return [row for row in payload.get("rules") or [] if isinstance(row, dict)]


def _apply_conversion(line: dict, rows: list[dict] | None) -> None:
    """D-11/D-12: show the converted quantity BESIDE the native one on the same
    row, or show nothing at all.

    Only a row whose ``from_unit`` equals the line's unit AND whose ``applies_to``
    names this scope_id or this quy cách is reused — a row that does not name the
    line never reaches it, and two matching rows are an engineer decision named as
    a conflict rather than a silent pick. The converted figure is a display of the
    SAME quantity, so it is never added into a total, and no tấm/m² factor or any
    other factor is a module constant."""
    if rows is None or line.get("raw") is None:
        return
    unit = str(line.get("unit") or "")
    scope_id = str(line.get("scope_id") or "")
    quy_cach = str(line.get("quy_cach") or "")
    matching: list[dict] = []
    for row in rows:
        if str(row.get("from_unit")) != unit:
            continue
        applies_to = [str(a) for a in (row.get("applies_to") or [])]
        if scope_id in applies_to or (quy_cach and quy_cach in applies_to):
            matching.append(row)
    if not matching:
        return
    if len(matching) > 1:
        line["conversion_conflict"] = (
            f"{len(matching)} approved conversion rows apply to {scope_id} "
            f"({unit}): "
            + ", ".join(
                f"{row.get('from_unit')}->{row.get('to_unit')} x{row.get('factor')}"
                for row in matching
            )
            + "; the native quantity stands and no factor is picked for the "
            "engineer (CUL-06, D-12)"
        )
        return
    row = matching[0]
    locator = row.get("basis") or row.get("locator")
    if not locator:
        line["conversion_conflict"] = (
            f"the approved conversion row {unit}->{row.get('to_unit')!r} carries "
            "no source basis: a factor the engineer cannot check against its "
            "source is never applied (D-11, D-12, T-11-01)"
        )
        return
    try:
        converted = _dec(line["raw"]) * _dec(row.get("factor"))
    except (ArithmeticError, ValueError, decimal.InvalidOperation):
        line["conversion_conflict"] = (
            f"the approved conversion factor {row.get('factor')!r} from {unit} is "
            "not a Decimal: no conversion is shown (CUL-06, T-11-09)"
        )
        return
    line["qty_converted"] = str(converted)
    line["unit_converted"] = str(row.get("to_unit") or "")
    line["conversion_rule"] = {
        "from_unit": unit,
        "to_unit": str(row.get("to_unit") or ""),
        "factor": str(row.get("factor")),
        "locator": locator,
    }


def _bind_mass(line: dict, kgm_rows: list[dict] | None) -> str | None:
    """CUL-05/D-08: bind one steel line's length to the approved kg/m row for its
    diameter. Returns the reason the line carries NO mass (length only, never a
    0), or None once kg is attached. Only a single non-conflicting row for this
    diameter is usable — two approved values are an engineer decision, and a
    missing row is a limitation, never a substituted standard weight. tấn is not
    computed here: the summary derives it from this same kg."""
    if line["unit"] != "m":
        return (
            f"the line's unit is {line['unit']!r}, not m: a kg/m row applies to a "
            "length only (CUL-05, D-08)"
        )
    diameter = _diameter_token(line.get("diameter"))
    if not diameter:
        return (
            "the line names no diameter, so no kg/m row can be selected (CUL-05, D-05)"
        )
    matching = [
        row
        for row in (kgm_rows or [])
        if _diameter_token(row.get("diameter")) == diameter
    ]
    if not matching:
        return (
            f"no token_valid kg/m row for diameter {diameter}: the length is shown "
            "without a mass and no 0 is written (CUL-05, D-07)"
        )
    values = {str(row.get("kg_per_m")) for row in matching}
    if len(values) > 1:
        return (
            f"two approved kg/m values for diameter {diameter} ("
            + ", ".join(sorted(values))
            + "): the engineer picks one before any mass is computed (CUL-05, D-07)"
        )
    row = matching[0]
    line["kg_per_m"] = str(row.get("kg_per_m"))
    line["kg"] = str(_dec(line["raw"]) * _dec(row.get("kg_per_m")))
    line["kg_locator"] = row.get("locator") or row.get("source")
    return None


def _mass_summary(lines: list[dict]) -> dict | None:
    """D-08: the mass summary by diameter, or None when no line carries a mass.

    ``kg`` is the quantity; ``tan`` is that same kg / 1000 shown beside it, so a
    line never lists two amounts to add. A diameter with no approved kg/m row has
    no entry here — an absent mass is absent, never a 0."""
    with_kg = [line for line in lines if line.get("kg") is not None]
    if not with_kg:
        return None
    by_diameter: dict[str, dict] = {}
    total_kg = Decimal(0)
    for line in with_kg:
        kg = _dec(line["kg"])
        total_kg += kg
        entry = by_diameter.setdefault(
            str(line.get("diameter") or ""),
            {
                "diameter": str(line.get("diameter") or ""),
                "length_m": Decimal(0),
                "kg_per_m": line.get("kg_per_m"),
                "kg": Decimal(0),
                "locator": line.get("kg_locator"),
            },
        )
        entry["length_m"] += _dec(line["raw"])
        entry["kg"] += kg
    return {
        "kg": str(total_kg),
        "tan": str(total_kg / Decimal(1000)),
        "by_diameter": [
            {**entry, "length_m": str(entry["length_m"]), "kg": str(entry["kg"])}
            for entry in by_diameter.values()
        ],
        "note": (
            "kg is the quantity; tấn is that same kg / 1000 shown beside it, never "
            "a second amount to add, and rounding the totals never changes it "
            "(CUL-05, D-08)"
        ),
    }


def _rule_for(rows: list[dict], unit: str, step: str, scope_id: str) -> dict | None:
    """The one row that applies, or None. Two disagreeing rows for the same
    (unit, step) are an engineer decision, never a silent winner pick (D-12)."""
    matching = [
        row
        for row in rows
        if str(row.get("unit")) == unit and str(row.get("step")) == step
    ]
    if not matching:
        return None
    distinct = {(str(r.get("places")), str(r.get("mode"))) for r in matching}
    if len(distinct) > 1:
        raise TakeoffError(
            [
                f"conflicting rounding rules for unit {unit} step {step}: "
                + ", ".join(f"places={p} mode={m}" for p, m in sorted(distinct))
                + f"; {scope_id} stays unrounded until the engineer picks one (D-13)"
            ]
        )
    return matching[0]


def _quantize(value: Decimal, row: dict, scope_id: str) -> str:
    mode_name = str(row.get("mode"))
    mode = getattr(decimal, mode_name, None)
    if mode is None:
        raise TakeoffError(
            [
                f"rounding rule mode {mode_name!r} is not a decimal rounding mode; "
                f"{scope_id} cannot be displayed (CUL-07, D-13)"
            ]
        )
    try:
        exponent = Decimal(1).scaleb(-int(row["places"]))
        return str(value.quantize(exponent, rounding=mode))
    except (decimal.InvalidOperation, ValueError, TypeError) as e:
        raise TakeoffError(
            [
                f"quantize failed for {value} with places={row.get('places')} "
                f"mode={mode_name}: {e} (CUL-07, T-11-09)"
            ]
        )


# ---------------------------------------------------------------------------
# compute (D-14 preview vs approved rule)
# ---------------------------------------------------------------------------


#: The two named totals of D-15 — a closed pair, so the engineer's chosen key
#: is always one of them and never a third invented name.
_TOTAL_KEYS = ("total_by_rule", "total_of_displayed")


def _effective_total(run_dir: Path) -> str:
    """The total the approved rounding table names as the used one (D-15): the
    table's own ``effective`` key, defaulting to ``total_by_rule``. A third name
    is a named error — the engineer's decision is never guessed."""
    payload = _load(rule_path(run_dir, "rounding")) or {}
    name = str(payload.get("effective") or "total_by_rule")
    if name not in _TOTAL_KEYS:
        raise TakeoffError(
            [
                f"rounding table effective {name!r} is not a named total; keys: "
                + ", ".join(_TOTAL_KEYS)
                + " (D-15)"
            ]
        )
    return name


def _two_totals(run_dir: Path, rows: list[dict], lines_out: list[dict], totals: dict) -> dict:
    """D-15: the rule total and the sum of displayed lines, side by side.

    ``total_by_rule`` quantizes the full-precision sum with the approved (unit,
    step ``total``) row; ``total_of_displayed`` adds the per-line quantized
    displays. Both are per NATIVE unit, so unlike units are never added into one
    number, and a unit with no approved total row gets NO rule total — it is
    named in ``missing_total_rule`` rather than quietly reusing another unit's
    row. ``difference`` is shown, never hidden and never patched with a
    compensating line."""
    by_rule: dict[str, dict] = {}
    of_displayed: dict[str, dict] = {}
    difference: dict[str, str] = {}
    missing: list[str] = []
    for unit in sorted(totals):
        # the sum of the DISPLAYED lines needs no total row — it is always
        # available and is always shown; only the rule total needs one
        displayed = sum(
            (
                _dec(line["displayed"])
                for line in lines_out
                if line["status"] == "ok"
                and line.get("rollup") != "part"
                and str(line.get("unit_native")) == unit
            ),
            Decimal(0),
        )
        of_displayed[unit] = {
            "value": str(displayed),
            "rule": "sum-of-rounded-lines",
        }
        rule = _rule_for(rows, unit, "total", unit)
        if rule is None:
            missing.append(unit)
            continue
        by_rule[unit] = {
            "value": _quantize(totals[unit], rule, unit),
            "rule": "line-sum-then-round",
        }
        difference[unit] = str(_dec(by_rule[unit]["value"]) - displayed)
    out = {
        "total_by_rule": by_rule,
        "total_of_displayed": of_displayed,
        "difference": difference,
        "effective": _effective_total(run_dir),
        "note": (
            "D-15: total_by_rule applies the approved (unit, step total) row to "
            "the full-precision sum and total_of_displayed adds the per-line "
            "displays; both are per native unit, the difference is shown and no "
            "line is ever added to make the two agree"
        ),
    }
    if missing:
        out["missing_total_rule"] = missing
    return out



def _line_unit(formula: str) -> str:
    unit = _FORMULA_UNITS.get(formula)
    if unit:
        return unit
    return "unknown"


def _group_unit(group: dict, formula: str) -> str:
    """The line's native unit: the unit the SOURCE used (D-11).

    A catalog x count group carries the unit of its unit_volume operand, copied
    verbatim at propose time; every other formula keeps its own result unit, so a
    collapsed group_count stays the volume its member formula produces."""
    unit = str(group.get("unit") or "")
    if unit:
        return unit
    return _line_unit(formula)


def _resolve_roles(run_dir: Path, refs) -> tuple[dict, dict, dict | None]:
    """Resolve every role binding of one group to its operand state (D-01)."""
    roles_out: dict[str, dict] = {}
    operands: dict[str, Decimal] = {}
    blocked: dict | None = None
    for role, ref in (refs or {}).items():
        resolved = resolve_operand(run_dir, ref if isinstance(ref, dict) else {}, role=role)
        roles_out[role] = resolved
        if resolved["state"] == "ok":
            operands[role] = _dec(resolved["value"])
        elif blocked is None or resolved["state"] == "conflict":
            blocked = resolved
    return roles_out, operands, blocked


def _state_line(group: dict, status: str, reason, locator=None) -> dict:
    """A line that is a listed STATE, not a computed quantity: no raw, no display
    and never a 0 (CUL-05, CUL-08)."""
    return {
        "scope_id": str(group.get("scope_id") or ""),
        "material": group.get("material"),
        "component": group.get("component"),
        "end": group.get("end"),
        "mark": group.get("mark") or "",
        "diameter": group.get("diameter") or "",
        "joint_type": group.get("joint_type") or "",
        "quy_cach": group.get("quy_cach") or "",
        "dot_ids": list(group.get("dot_ids") or []),
        "member_ids": list(group.get("member_ids") or []),
        "formula": group.get("formula"),
        "roles": {},
        "parts": list(group.get("parts") or []),
        "note": group.get("note") or "",
        "locator": group.get("locator") if locator is None else locator,
        "rollup": group.get("rollup"),
        "unit": None,
        "raw": None,
        "displayed": None,
        "status": status,
        "reason": reason,
    }


def _compute_line(
    run_dir: Path, group: dict, rows, kgm_rows, conversions, computed: dict, units: dict
) -> tuple[dict, Decimal | None]:
    formula = str(group.get("formula") or "")
    group_status = str(group.get("status") or "proposed")
    if group_status in _EXCLUSION_STATUS:
        # a listed exclusion or adjustment is never run through FORMULAS: it is a
        # state with its locator, not a line and not a 0 (CUL-08, T-11-06)
        return _state_line(
            group,
            group_status,
            "listed as a dossier state, never computed as geometry (CUL-08, D-16)",
        ), None
    member_formula = str(group.get("member_formula") or "")
    collapsed = formula == "group_count" and member_formula in FORMULAS
    roles_out, operands, blocked = _resolve_roles(run_dir, group.get("roles"))

    line = {
        "scope_id": str(group.get("scope_id") or ""),
        "material": group.get("material"),
        "component": group.get("component"),
        "end": group.get("end"),
        "mark": group.get("mark") or "",
        "diameter": group.get("diameter") or "",
        "joint_type": group.get("joint_type") or "",
        "quy_cach": group.get("quy_cach") or "",
        "dot_ids": list(group.get("dot_ids") or []),
        "member_ids": list(group.get("member_ids") or []),
        "formula": formula,
        "roles": roles_out,
        "parts": list(group.get("parts") or []),
        "note": group.get("note") or "",
        "locator": group.get("locator"),
        "rollup": group.get("rollup"),
        "unit": _group_unit(group, formula),
        "raw": None,
        "displayed": None,
        "status": "missing_operand",
    }
    if blocked is not None and blocked["state"] == "conflict":
        return {**line, "status": "conflict", "reason": blocked.get("reason")}, None
    if blocked is not None:
        return {**line, "reason": blocked.get("reason")}, None

    if formula == "sum_parts":
        parts = [str(p) for p in (group.get("parts") or [])]
        children = [computed.get(p) for p in parts]
        if not children or any(value is None for value in children):
            return {
                **line,
                "status": "missing_operand",
                "reason": "a part of this group is not computable yet (D-03)",
            }, None
        child_units = {units.get(p, "unknown") for p in parts}
        if len(child_units) > 1:
            return {
                **line,
                "status": "conflict",
                "reason": (
                    "the parts of this group carry different units ("
                    + ", ".join(sorted(child_units))
                    + "); unlike units are never added together (CUL-06, D-10)"
                ),
            }, None
        # a rollup carries its parts' unit, so its own rounding row applies to it
        line["unit"] = child_units.pop()
    try:
        if collapsed:
            if not line["dot_ids"]:
                return {
                    **line,
                    "status": "missing_operand",
                    "reason": (
                        "a collapsed group names no đốt mã: the count cannot be "
                        "verified and is never invented (CUL-05, D-02)"
                    ),
                }, None
            count = Decimal(len(line["dot_ids"]))
            unit_volume = FORMULAS[member_formula][1](operands)
            line["member_formula"] = member_formula
            line["member"] = {"formula": member_formula, "roles": roles_out}
            line["roles"] = {
                "unit_volume": {
                    "role": "unit_volume",
                    "state": "ok",
                    "value": str(unit_volume),
                    "unit": line["unit"],
                    "formula": member_formula,
                },
                "count": {
                    "role": "count",
                    "state": "ok",
                    "value": str(count),
                    "unit": "cai",
                    "locator": {
                        "kind": "collapsed_dot_ids",
                        "dot_ids": list(line["dot_ids"]),
                    },
                },
            }
            raw = FORMULAS["group_count"][1](
                {"unit_volume": unit_volume, "count": count}
            )
        elif formula == "sum_parts":
            raw = sum(children, Decimal(0))
        else:
            raw = FORMULAS[formula][1](operands)
    except (KeyError, ArithmeticError, decimal.InvalidOperation) as e:
        return {
            **line,
            "status": "missing_operand",
            "reason": f"formula {formula} could not be evaluated: {e}",
        }, None

    line["raw"] = str(raw)
    # D-11: the native quantity in the SOURCE unit stands on the row; a converted
    # figure is an extra display of that same row, never a second addend
    line["qty_native"] = str(raw)
    line["unit_native"] = line["unit"]
    _apply_conversion(line, conversions)
    if formula == "steel_len":
        # CUL-05/D-08: a steel line is a LENGTH first; its mass is bound only by
        # an approved in-run kg/m row for its diameter, and a missing table leaves
        # the length alone with no kg and no 0 (T-11-06)
        mass_reason = _bind_mass(line, kgm_rows)
        if mass_reason is not None:
            return {**line, "status": "missing_mass", "reason": mass_reason}, raw
    if rows is None:
        # the raw Decimal is still returned for a sum_parts child to use; only the
        # DISPLAY and the final total are withheld while the rule is pending (D-14)
        return {**line, "status": "preview_unrounded"}, raw
    rule = _rule_for(rows, line["unit"], "line", line["scope_id"])
    if rule is None:
        return {
            **line,
            "status": "preview_unrounded",
            "reason": (
                f"no approved rounding row for unit {line['unit']} step line; the "
                "line stays unrounded until the engineer approves one (D-13)"
            ),
        }, raw
    return {**line, "status": "ok", "displayed": _quantize(raw, rule, line["scope_id"])}, raw


def compute(run_dir) -> dict:
    """Compute every line group at full Decimal precision and write results.json.

    With a token_valid rounding table the displayed value comes from that per-unit
    row only; without one every computable line is ``preview_unrounded`` with the
    missing rule named, the values stay full-precision Decimal strings and no final
    total is produced (D-14). Only ``ok`` lines reach a total, so a missing operand
    is never a silent 0 (CUL-05, T-11-06); a line marked ``rollup: part`` is a
    detail of its parent and never a second amount (D-03). A steel line carries
    its mass only from an approved in-run kg/m row for its diameter; without one
    it stays ``missing_mass`` with the length alone and no kg (CUL-05, D-07).

    Every computed line carries its native quantity and unit (``qty_native`` /
    ``unit_native``) and a joint line may additionally show a converted figure
    from an approved run-scoped conversion row (D-11); totals bucket by the native
    unit, so unlike units are separate lists and a converted display never becomes
    a second addend (CUL-06, D-10). A preview writes no culvert_takeoff row."""
    run_dir = Path(run_dir)
    lines = _load(lines_path(run_dir))
    if not lines or not lines.get("groups"):
        raise TakeoffError(
            ["no takeoff line groups: propose them first (CUL-01, D-01)"]
        )
    rows = _rounding_rows(run_dir)
    kgm_rows = _kgm_rows(run_dir)
    conversions = _conversion_rows(run_dir)
    excluded = _exclusions(run_dir)
    computed: dict[str, Decimal] = {}
    units: dict[str, str] = {}
    lines_out: list[dict] = []
    totals: dict[str, Decimal] = {}
    for group in lines["groups"]:
        item = excluded.get(str(group.get("scope_id") or ""))
        if item is not None:
            # CUL-08: a listed identity is shown as its state with the source
            # locator and is omitted from every total — never a 0
            listed = _state_line(
                group,
                str(item.get("status")),
                item.get("note")
                or "listed on exclusions.json with a source locator (CUL-08)",
                locator=item.get("locator"),
            )
            lines_out.append(listed)
            continue
        line, raw = _compute_line(
            run_dir, group, rows, kgm_rows, conversions, computed, units
        )
        if raw is not None:
            computed[line["scope_id"]] = raw
            units[line["scope_id"]] = line["unit"]
            if line["status"] == "ok" and line.get("rollup") != "part":
                # only an ok line reaches a total: any other status is a state,
                # never a 0 (CUL-05, T-11-06), and a part is already in its parent.
                # The bucket is the NATIVE unit and the addend is the native
                # quantity, so unlike units stay separate lists and a converted
                # display can never reach a total (CUL-06, D-10, D-11)
                native_unit = str(line["unit_native"])
                totals[native_unit] = totals.get(native_unit, Decimal(0)) + _dec(
                    line["qty_native"]
                )
        lines_out.append(line)

    chua_chot = any(line["status"] == "preview_unrounded" for line in lines_out)
    any_ok = any(line["status"] == "ok" for line in lines_out)
    thieu_kgm = any(line["status"] == "missing_mass" for line in lines_out)
    totals_out = None
    if not chua_chot and any_ok:
        # the full-precision per-unit sum stays the bucket; the D-15 pair of
        # totals rides beside it and never replaces a native-unit total
        totals_out = {unit: str(value) for unit, value in totals.items()}
        if rows is not None:
            totals_out.update(_two_totals(run_dir, rows, lines_out, totals))
    results = {
        "status": (
            "preview_unrounded"
            if chua_chot
            else ("missing_mass" if thieu_kgm else "ok")
        ),
        "chua_chot": chua_chot,
        "missing_rule": "rounding" if chua_chot else ("kgm" if thieu_kgm else None),
        "lines": lines_out,
        "mass": _mass_summary(lines_out),
        "totals": totals_out,
        "note": (
            "full-precision Decimal strings; only 'ok' lines are summed and a "
            "status other than ok is never a 0 (D-14, CUL-05)"
        ),
    }
    _write(results_path(run_dir), results)
    return results


# ---------------------------------------------------------------------------
# approvals (content-hashed, one per artifact — D-16)
# ---------------------------------------------------------------------------


def approve_rule(
    run_dir, kind, reviewer, driver: str = "cli", human_evidence: dict | None = None
) -> dict:
    """The culvert_rule row over the stored rules/{kind}.json. The rule table is
    NOT rewritten: token_valid keeps matching current content, so editing the table
    or re-proposing stale-dates the row and every dependent line (MAP-06)."""
    run_dir = Path(run_dir)
    kind = _valid_id(kind, "rule kind")
    if kind not in RULE_KINDS:
        raise TakeoffError(
            [f"unknown rule kind {kind!r}; kinds: " + ", ".join(RULE_KINDS) + " (D-13)"]
        )
    payload = _load(rule_path(run_dir, kind))
    if not payload:
        raise TakeoffError(
            [f"no {kind} rule table: propose it first (kcs culvert --rule-propose --kind {kind})"]
        )
    if kind == "purchase" and (basis_errors := _purchase_rule_errors(payload)):
        raise TakeoffError(basis_errors)
    row = {
        "kind": kind,
        "summary_hash": summary_hash(payload),
        "approved": True,
        "gate": "culvert_rule",
        "reviewer": reviewer,
    }
    row.update(
        official_provenance(
            "culvert_rule",
            "culvert_rule_approve",
            (
                f"culvert {kind} rule table ({payload.get('version')}) approved with "
                f"{len(payload.get('rules') or [])} row(s)"
            ),
            payload,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return row


def approve_group(
    run_dir, scope_id, reviewer, driver: str = "cli", human_evidence: dict | None = None
) -> dict:
    """The culvert_takeoff row over ONE persisted line group. The group is not
    rewritten, so a role/formula/rule change alters its content hash and
    stale-dates this token and only this scope (D-16, MAP-06)."""
    run_dir = Path(run_dir)
    lines = _load(lines_path(run_dir))
    groups = (lines or {}).get("groups") or []
    matching = [g for g in groups if str(g.get("scope_id") or "") == str(scope_id)]
    if not matching:
        known = ", ".join(sorted(str(g.get("scope_id") or "") for g in groups)) or "none"
        raise TakeoffError(
            [
                f"no takeoff line group {scope_id}; groups: {known} (D-16 per-scope "
                "approval)"
            ]
        )
    group = matching[0]
    row = {
        "scope_id": str(scope_id),
        "summary_hash": summary_hash(group),
        "approved": True,
        "gate": "culvert_takeoff",
        "reviewer": reviewer,
    }
    row.update(
        official_provenance(
            "culvert_takeoff",
            "culvert_takeoff_approve",
            (
                f"takeoff line group {scope_id} ({group.get('material')} "
                f"{group.get('component')}) approved: formula {group.get('formula')}, "
                f"{len(group.get('roles') or {})} role(s); missing groups stay pending "
                "(D-16)"
            ),
            group,
            reviewer,
            driver=driver,
            human_evidence=human_evidence,
        )
    )
    return row
