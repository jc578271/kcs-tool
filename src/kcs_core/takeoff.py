"""Phase 11 culvert takeoff (CUL-01..CUL-08, D-01..D-16).

One named-formula core over APPROVED operands: every formula parameter carries a
role bound to a token_valid culvert_operand field, never inferred from a field id
(D-01), and the five formulas are a closed registry (CUL-01). Quantities stay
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
}

#: The result unit each formula produces; group_count and sum_parts inherit from
#: their operand/children. Never a module-wide rounding constant (D-13).
_FORMULA_UNITS = {
    "rect_lwh_n": "m3",
    "tri_lwh_n": "m3",
    "len_area": "m3",
    "group_count": "m3",
    "sum_parts": None,
}

LINE_STATUS = (
    "ok",
    "preview_unrounded",
    "missing_mass",
    "missing_operand",
    "conflict",
    "observed_out_of_scope",
    "adjustment_note",
)

RULE_KINDS = ("kgm", "conversion", "rounding")

_ADDRESS = re.compile(r"^([A-Z]+)(\d+)$")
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
        view = culvert.operand_view(run_dir, eid, field_ids=[fid])
    except (CulvertError, pdfimg.PdfImgError) as e:
        return {
            **out,
            "state": "operand_not_approved",
            "reason": "; ".join(getattr(e, "errors", None) or [str(e)]),
        }
    if not any(
        row.get("gate") == "culvert_operand"
        and str(row.get("evidence_id") or "") == eid
        and token_valid(row, view)
        for row in _approval_rows(run_dir)
    ):
        return {
            **out,
            "state": "operand_not_approved",
            "reason": f"no token_valid culvert_operand row covers {eid} (D-14)",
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
    Each group starts status ``proposed``; the computed LINE_STATUS lands in
    results.json."""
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
        roles = raw.get("roles") if isinstance(raw.get("roles"), dict) else {}
        groups.append(
            {
                "scope_id": scope_id,
                "material": str(raw.get("material") or ""),
                "component": str(raw.get("component") or ""),
                "end": raw.get("end"),
                "dot_ids": [str(d) for d in (raw.get("dot_ids") or [])],
                "formula": formula,
                "roles": {str(k): dict(v) for k, v in roles.items()},
                "parts": [str(p) for p in (raw.get("parts") or [])],
                "note": str(raw.get("note") or ""),
                "status": "proposed",
            }
        )
    if errors:
        raise TakeoffError(errors)
    payload = {"groups": groups, "status": "proposed"}
    _write(lines_path(run_dir), payload)
    return payload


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


def _next_version(run_dir: Path, kind: str) -> str:
    stored = _load(rule_path(run_dir, kind)) or {}
    current = str(stored.get("version") or "")
    match = re.match(r"^proposed-(\d+)$", current)
    return f"proposed-{int(match.group(1)) + 1 if match else 1}"


def propose_rule(run_dir, kind, rules=None) -> dict:
    """Write run/culvert/rules/{kind}.json as a PROPOSAL (D-07, D-12, D-13).

    ``kind`` is one of RULE_KINDS. For kind ``rounding`` with no caller rules the
    D-13 survey runs and its candidate rows ARE the proposal — an empty survey
    writes rules [] and leaves the checkpoint to ask rather than inventing places
    or modes. A caller-supplied rules list is an override and is persisted as
    given. No ledger row is appended."""
    run_dir = Path(run_dir)
    kind = _valid_id(kind, "rule kind")
    if kind not in RULE_KINDS:
        raise TakeoffError(
            [f"unknown rule kind {kind!r}; kinds: " + ", ".join(RULE_KINDS) + " (D-13)"]
        )
    if rules is not None and not isinstance(rules, list):
        raise TakeoffError([f"--rules for kind {kind} must be a JSON list (D-13)"])
    if rules is None and kind == "rounding":
        candidates = discover_rounding(run_dir)
        rules_out = candidates
        source_locators = [
            {"sheet": c["basis"]["sheet"], "address": c["basis"]["address"]}
            for c in candidates
        ]
        basis = {
            "note": (
                "D-13 survey of the persisted evidence store: unit/step candidates "
                "with a display-only number_format basis, no places and no mode "
                "selected"
            ),
            "candidate_count": len(candidates),
        }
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


def _line_unit(formula: str) -> str:
    unit = _FORMULA_UNITS.get(formula)
    if unit:
        return unit
    return "unknown"


def _compute_line(run_dir: Path, group: dict, rows, computed: dict) -> tuple[dict, Decimal | None]:
    formula = str(group.get("formula") or "")
    roles_out: dict[str, dict] = {}
    operands: dict[str, Decimal] = {}
    blocked: dict | None = None
    for role, ref in (group.get("roles") or {}).items():
        resolved = resolve_operand(run_dir, ref if isinstance(ref, dict) else {}, role=role)
        roles_out[role] = resolved
        if resolved["state"] == "ok":
            operands[role] = _dec(resolved["value"])
        elif blocked is None or resolved["state"] == "conflict":
            blocked = resolved

    line = {
        "scope_id": str(group.get("scope_id") or ""),
        "material": group.get("material"),
        "component": group.get("component"),
        "end": group.get("end"),
        "dot_ids": list(group.get("dot_ids") or []),
        "formula": formula,
        "roles": roles_out,
        "parts": list(group.get("parts") or []),
        "note": group.get("note") or "",
        "unit": _line_unit(formula),
        "raw": None,
        "displayed": None,
        "status": "missing_operand",
    }
    if blocked is not None and blocked["state"] == "conflict":
        return {**line, "status": "conflict", "reason": blocked.get("reason")}, None
    if blocked is not None:
        return {**line, "reason": blocked.get("reason")}, None

    if formula == "sum_parts":
        children = [computed.get(str(p)) for p in (group.get("parts") or [])]
        if not children or any(value is None for value in children):
            return {
                **line,
                "status": "missing_operand",
                "reason": "a part of this group is not computable yet (D-03)",
            }, None
        raw = sum(children, Decimal(0))
    else:
        try:
            raw = FORMULAS[formula][1](operands)
        except (KeyError, ArithmeticError, decimal.InvalidOperation) as e:
            return {
                **line,
                "status": "missing_operand",
                "reason": f"formula {formula} could not be evaluated: {e}",
            }, None

    line["raw"] = str(raw)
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
    is never a silent 0 (CUL-05, T-11-06); a preview writes no culvert_takeoff
    row."""
    run_dir = Path(run_dir)
    lines = _load(lines_path(run_dir))
    if not lines or not lines.get("groups"):
        raise TakeoffError(
            ["no takeoff line groups: propose them first (CUL-01, D-01)"]
        )
    rows = _rounding_rows(run_dir)
    computed: dict[str, Decimal] = {}
    lines_out: list[dict] = []
    totals: dict[str, Decimal] = {}
    for group in lines["groups"]:
        line, raw = _compute_line(run_dir, group, rows, computed)
        if raw is not None:
            computed[line["scope_id"]] = raw
            if line["status"] == "ok":
                # only an ok line reaches a total: any other status is a state,
                # never a 0 (CUL-05, T-11-06)
                totals[line["unit"]] = totals.get(line["unit"], Decimal(0)) + raw
        lines_out.append(line)

    chua_chot = any(line["status"] == "preview_unrounded" for line in lines_out)
    any_ok = any(line["status"] == "ok" for line in lines_out)
    results = {
        "status": "preview_unrounded" if chua_chot else "ok",
        "chua_chot": chua_chot,
        "missing_rule": "rounding" if chua_chot else None,
        "lines": lines_out,
        "totals": (
            None
            if chua_chot or not any_ok
            else {unit: str(value) for unit, value in totals.items()}
        ),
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


def approve_rule(run_dir, kind, reviewer, driver: str = "cli") -> dict:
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
        )
    )
    return row


def approve_group(run_dir, scope_id, reviewer, driver: str = "cli") -> dict:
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
        )
    )
    return row
