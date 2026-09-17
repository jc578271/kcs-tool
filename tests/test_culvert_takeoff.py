"""Phase 11 Wave 0: named culvert takeoff tests (CUL-01..CUL-08, MAP-06,
RUN-02, D-01..D-16).

Every import of kcs_core.takeoff and of the later op_culvert_takeoff_* /
op_culvert_rule_* ops lives INSIDE a test body so collection succeeds while
those modules/ops are still unwritten (Nyquist Wave 0, same discipline as
tests/test_culvert_evidence.py and tests/test_pdf_calibration.py). The five
tracer bodies (CUL-01 named formula, CUL-07 preview + D-13 survey, audit key
registration, op_pending) went green in 11-01 Task 2; the CUL-01 grouping/
parts/edit, CUL-02 both-ends, CUL-03 materials and CUL-08 exclusion bodies go
green in 11-02; steel/kgm/joints/two-totals/convention-units/stale-token bodies
stay RED until the later plans that own them.

Fixtures are in-test synthetic run dirs written under runs/ + run/culvert/;
live templates/ files are NEVER expected answers (D-16) and no workbook digit
is pinned as an approved number. Run with PYTHONUTF8=1 (Vietnamese sheet
names, D-16).
"""

import json
from pathlib import Path

RV = "Tran Thi Lan"

#: The synthetic operand evidence ids one _culvert_run() call creates.
_CULVERT_OPERANDS = {
    "length": "5.5",
    "width": "2.0",
    "height": "2.0",
    "member_count": "3",
}


# ---------------------------------------------------------------------------
# in-test fixtures (never read templates/ as answers, D-16)
# ---------------------------------------------------------------------------


def _write_json(path: Path, payload) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _approvals(run_dir) -> list[dict]:
    path = Path(run_dir) / "approvals.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _takeoff_code(takeoff) -> str:
    """The module source WITHOUT its docstring: a docstring may NAME what the
    code is forbidden to do, the code may not do it."""
    source = Path(takeoff.__file__).read_text(encoding="utf-8")
    return source.replace(takeoff.__doc__ or "", "")


def _takeoff_imports(takeoff) -> str:
    """The import lines of the module, for the no-earthwork-policy check."""
    return "\n".join(
        line
        for line in Path(takeoff.__file__).read_text(encoding="utf-8").splitlines()
        if line.strip().startswith(("import ", "from "))
    )


def _culvert_run(tmp_path, values=None) -> Path:
    """A synthetic culvert run with token-valid OPERAND evidence.

    One recorded source, then for each role one persisted field proposal, one
    convention table, one operand view and the three ledger rows (culvert_extract
    + culvert_convention + culvert_operand) whose summary_hash matches the
    stored content, so profile.token_valid succeeds without any op call. The
    helper never imports kcs_core.takeoff: Wave 0 collection stays green while
    the module is unwritten (Phase 09/10 convention)."""
    from kcs_core.profile import summary_hash
    from kcs_core.run import start_run

    src = tmp_path / "cul.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic culvert takeoff source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    rows: list[dict] = []
    for role, raw in (values or _CULVERT_OPERANDS).items():
        eid = f"cul-{role}"
        record = {
            "evidence_id": eid,
            "raw": raw,
            "value": raw,
            "locator": {
                "source": str(src),
                "page": 0,
                "space": "unrotated_mediabox",
                "bbox": ["10", "10", "20", "20"],
            },
            "status": "proposed",
        }
        _write_json(run_dir / "culvert" / "proposals" / f"{eid}.json", record)
        conv = {
            "region_id": eid,
            "columns": [{"column_id": "col-1", "unit": "unknown", "examples": []}],
            "status": "proposed",
        }
        _write_json(run_dir / "culvert" / "conventions" / f"{eid}.json", conv)
        view = {
            "evidence_id": eid,
            "evidence_hash": summary_hash(record),
            "convention_hash": summary_hash(conv),
            "field_ids": [eid],
        }
        _write_json(run_dir / "culvert" / "operands" / f"{eid}.json", view)
        rows.append(
            {
                "gate": "culvert_extract",
                "evidence_id": eid,
                "field_ids": [eid],
                "summary_hash": summary_hash(record),
                "approved": True,
                "reviewer": RV,
            }
        )
        rows.append(
            {
                "gate": "culvert_convention",
                "region_id": eid,
                "summary_hash": summary_hash(conv),
                "approved": True,
                "reviewer": RV,
            }
        )
        rows.append(
            {
                "gate": "culvert_operand",
                "evidence_id": eid,
                "field_ids": [eid],
                "summary_hash": summary_hash(view),
                "approved": True,
                "reviewer": RV,
            }
        )
    _write_json(run_dir / "approvals.json", rows)
    return run_dir


def _write_xlsx_evidence(run_dir, name="abcd1234-KL.BT C30.json", cells=None) -> Path:
    """Persisted xlsx evidence (Phase 09 store) for the D-13 survey scan: the
    survey reads these JSON records only — never openpyxl, never the source."""
    return _write_json(
        Path(run_dir) / "culvert" / "xlsx" / name,
        {
            "source": "<synthetic>",
            "sha256": "a" * 64,
            "sheet": "KL.BT C30",
            "cells": cells if cells is not None else _SURVEY_CELLS,
        },
    )


_SURVEY_CELLS = [
    # an adjacent header naming the unit (row 4, one above the F5 data cell)
    {"id": "abcd1234-x-KL.BT C30-F4", "sheet": "KL.BT C30", "address": "F4", "raw": "m3", "value": None},
    {
        "id": "abcd1234-x-KL.BT C30-F5",
        "sheet": "KL.BT C30",
        "address": "F5",
        "raw": None,
        "value": "65.136",
        "formula": "+C5*D5*E5",
        "cached": "65.136",
        "number_format": "#,##0.000",
    },
    {
        "id": "abcd1234-x-KL.BT C30-F6",
        "sheet": "KL.BT C30",
        "address": "F6",
        "raw": None,
        "value": "12.5",
        "formula": "=SUM(F5:F5)",
        "cached": "12.5",
        "number_format": "#,##0.000",
    },
    {
        # a SECOND format for the same (unit, step): both candidates stay
        "id": "abcd1234-x-KL.BT C30-F7",
        "sheet": "KL.BT C30",
        "address": "F7",
        "raw": None,
        "value": "1.5",
        "formula": "+F5/10",
        "cached": "1.5",
        "number_format": "#,##0.00",
    },
]

#: A round number the survey candidate would display as 65.136 / 12.5: the
#: engineer-approved override used by the 11-01 tracer (D-13 caller JSON).
ROUNDING_OVERRIDE = [
    {
        "unit": "m3",
        "step": "line",
        "places": 3,
        "mode": "ROUND_HALF_UP",
        "basis": {"sheet": "KL.BT C30", "address": "F5", "note": "caller override (D-13)"},
        "examples": [{"raw": "66.000"}],
    },
    {
        "unit": "m3",
        "step": "total",
        "places": 2,
        "mode": "ROUND_HALF_UP",
        "basis": {"sheet": "KL.BT C30", "address": "F6", "note": "caller override (D-13)"},
        "examples": [{"raw": "66.000"}],
    },
]


def _binding(scope_id="c30-body-g1", formula="rect_lwh_n", roles=None, **over) -> dict:
    """One lines.json group binding (D-01/D-02/D-16): every role value names the
    evidence id, the field id and the unit; the role NAME is the dict key and is
    never derived from the field id (D-01)."""
    group = {
        "scope_id": scope_id,
        "material": "C30",
        "component": "body",
        "end": "g1",
        "dot_ids": ["dot-1", "dot-2", "dot-3"],
        "formula": formula,
        "roles": (
            roles
            if roles is not None
            else {
                role: {"evidence_id": f"cul-{role}", "field_id": f"cul-{role}", "unit": unit}
                for role, unit in (
                    ("length", "m"),
                    ("width", "m"),
                    ("height", "m"),
                    ("member_count", "cai"),
                )
            }
        ),
        "parts": [],
        "note": "3 đốt thân cống 2x2",
        "unit": "m3",
    }
    group.update(over)
    return group


BINDINGS = [_binding()]

#: 5.5 x 2.0 x 2.0 x 3 at full Decimal precision — never a float product.
C30_RAW = "66.000"

#: The D-15 block that rides INSIDE results["totals"] beside the native unit
#: buckets (11-05): the four named keys, the units whose (unit, step total) row
#: is missing, and the explanatory note. None of them is a unit bucket.
_D15_KEYS = (
    "total_by_rule",
    "total_of_displayed",
    "difference",
    "effective",
    "missing_total_rule",
    "note",
)


def _buckets(totals: dict) -> dict:
    """The per-unit native buckets of a totals block — unlike native units are
    separate buckets and the D-15 pair never adds a unit of its own (D-10)."""
    return {unit: value for unit, value in totals.items() if unit not in _D15_KEYS}


# ---------------------------------------------------------------------------
# CUL-01: named formulas over approved operands (tracer: 11-01 Task 2)
# ---------------------------------------------------------------------------


def test_cul01_named_formula_roles(tmp_path):
    """A C30 takeoff line carries one of the named formulas and a role-bearing
    operand per parameter; a formula outside FORMULAS is refused and takeoff.py
    never imports the earthwork policy (CUL-01, D-01, T-11-01)."""
    from kcs_core import ops, takeoff

    run_dir = _culvert_run(tmp_path)
    payload = takeoff.propose_lines(run_dir, BINDINGS)
    assert set(takeoff.FORMULAS) == {
        "rect_lwh_n",
        "tri_lwh_n",
        "len_area",
        "group_count",
        "sum_parts",
        "steel_len",
    }
    assert payload["groups"][0]["formula"] == "rect_lwh_n"
    assert payload["status"] == "proposed"
    refused = [{**BINDINGS[0], "formula": "cell_cached_total"}]
    try:
        takeoff.propose_lines(run_dir, refused)
    except takeoff.TakeoffError as e:
        assert "cell_cached_total" in str(e)
    else:  # pragma: no cover - a cached workbook total is never a formula
        raise AssertionError("a formula outside FORMULAS must be refused (CUL-01)")

    env = ops.op_culvert_takeoff_compute(str(run_dir))
    assert env["status"] == "ok", env
    line = env["data"]["canonical_payload"]["lines"][0]
    assert line["formula"] == "rect_lwh_n"
    assert set(line["roles"]) == set(takeoff.FORMULAS["rect_lwh_n"][0])
    assert line["raw"] == C30_RAW
    assert isinstance(line["raw"], str)

    imports = _takeoff_imports(takeoff)
    for forbidden in ("GoldenProfile", "compute_aea", "ReconcileRow"):
        assert forbidden not in imports, forbidden
        assert not hasattr(takeoff, forbidden), forbidden


def _lines_json(run_dir) -> dict:
    return json.loads(
        (Path(run_dir) / "culvert" / "takeoff" / "lines.json").read_text(encoding="utf-8")
    )


#: One đốt of the 2x2 body as a PER-ĐỐT formula: length x area, no count role of
#: its own, so the group count can only come from the mã list (D-02).
PER_DOT_ROLES = {
    "length": {"evidence_id": "cul-length", "field_id": "cul-length", "unit": "m"},
    "area": {"evidence_id": "cul-height", "field_id": "cul-height", "unit": "m2"},
}
#: Every row shares this display name: a shared name alone never merges (D-02).
BODY_NOTE = "thân cống 2x2, một đốt"


def test_cul01_dot_grouping_splits_on_geometry(tmp_path):
    """Identical đốt (same material, component, named formula, operand sources,
    units and end) collapse to ONE group_count line × the counted đốt with every
    mã kept in dot_ids; a geometry difference splits; a shared display name alone
    never merges and a second implicit count is refused (CUL-01, D-02, T-11-01)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path, {**_CULVERT_OPERANDS, "height_b": "2.5"})
    other_height = {
        **PER_DOT_ROLES,
        "length": {"evidence_id": "cul-height_b", "field_id": "cul-height_b", "unit": "m"},
    }
    bindings = [
        _binding("c30-body-dot-1", formula="len_area", roles=PER_DOT_ROLES,
                 dot_ids=["dot-1"], note=BODY_NOTE),
        _binding("c30-body-dot-2", formula="len_area", roles=PER_DOT_ROLES,
                 dot_ids=["dot-2"], note=BODY_NOTE),
        # same material/component/end/note, ONE operand source differs (D-02)
        _binding("c30-body-dot-3", formula="len_area", roles=other_height,
                 dot_ids=["dot-3"], note=BODY_NOTE),
    ]
    env = ops.op_culvert_takeoff_propose(str(run_dir), bindings)
    assert env["status"] == "ok", env

    groups = _lines_json(run_dir)["groups"]
    assert [g["scope_id"] for g in groups] == ["c30-body-dot-1", "c30-body-dot-3"]
    collapsed = groups[0]
    assert collapsed["formula"] == "group_count"  # the only count multiplier
    assert collapsed["dot_ids"] == ["dot-1", "dot-2"]
    assert collapsed["member_formula"] == "len_area"

    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    grouped, split = results["lines"]
    assert grouped["dot_ids"] == ["dot-1", "dot-2"]  # identity kept for counting
    assert grouped["roles"]["count"]["value"] == "2"
    assert grouped["roles"]["unit_volume"]["value"] == "11.00"  # 5.5 x 2.0
    assert grouped["raw"] == "22.00"  # one đốt x 2 đốt, never x 3 đốt again
    assert split["formula"] == "len_area"
    assert split["dot_ids"] == ["dot-3"]
    assert split["raw"] == "5.00"

    twice = [
        _binding("c30-body-a", note=BODY_NOTE),
        _binding("c30-body-b", dot_ids=["dot-4"], note=BODY_NOTE),
    ]
    refused = ops.op_culvert_takeoff_propose(str(run_dir), twice)
    assert refused["status"] == "error", refused
    assert any("member_count" in e for e in refused["errors"]), refused
    assert [g["scope_id"] for g in _lines_json(run_dir)["groups"]] == [
        "c30-body-dot-1",
        "c30-body-dot-3",
    ]


def test_cul01_parts_not_double_counted(tmp_path):
    """A sum_parts parent names its parts and is the only one of the two that
    reaches the material total: the parts are never added a second time (CUL-01,
    D-03)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    detail = "c30-body-g1"
    rollup = "c30-body-rollup"
    bindings = [
        _binding(detail, note="chi tiết đốt"),
        _binding(rollup, formula="sum_parts", roles={}, parts=[detail], note="diễn giải"),
    ]
    env = ops.op_culvert_takeoff_propose(str(run_dir), bindings)
    assert env["status"] == "ok", env
    assert [g.get("rollup") for g in _lines_json(run_dir)["groups"]] == ["part", None]

    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    detail_line, rollup_line = results["lines"]
    assert rollup_line["formula"] == "sum_parts"
    assert rollup_line["parts"] == [detail]
    assert rollup_line["unit"] == "m3"  # inherited from its parts, not a constant
    assert rollup_line["raw"] == detail_line["raw"]
    assert rollup_line["status"] == "ok"
    assert detail_line["rollup"] == "part"
    assert results["totals"]["m3"] == detail_line["raw"]  # 66.000, never 132.000


def test_cul01_edit_lines_validates_then_rewrites(tmp_path):
    """edit_lines validates EVERY patch before writing anything, then rewrites
    lines.json with a before/after preview: the edited group re-hashes and the
    untouched group keeps its content hash (CUL-01, D-15, MAP-06)."""
    from kcs_core import ops, takeoff
    from kcs_core.profile import summary_hash

    run_dir = _culvert_run(tmp_path)
    other = {
        **PER_DOT_ROLES,
        "length": {"evidence_id": "cul-width", "field_id": "cul-width", "unit": "m"},
    }
    bindings = [
        _binding("c30-body-g1"),
        _binding("c30-body-g2", formula="len_area", roles=other, dot_ids=["dot-4"]),
    ]
    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    before = {g["scope_id"]: summary_hash(g) for g in _lines_json(run_dir)["groups"]}

    bad = [
        {"scope_id": "c30-body-g1", "op": "set_note", "payload": "sửa"},
        {"scope_id": "c30-body-nope", "op": "set_note", "payload": "x"},
        {"scope_id": "c30-body-g2", "op": "set_total", "payload": "0"},
    ]
    try:
        takeoff.edit_lines(run_dir, bad)
    except takeoff.TakeoffError as e:
        assert any("c30-body-nope" in m for m in e.errors), e.errors
        assert any("set_total" in m for m in e.errors), e.errors
    else:  # pragma: no cover - an invalid batch must write nothing at all
        raise AssertionError("an invalid batch must refuse the whole list (D-15)")
    assert {g["scope_id"]: summary_hash(g) for g in _lines_json(run_dir)["groups"]} == before

    good = [
        {"scope_id": "c30-body-g1", "op": "set_role",
         "payload": {"role": "height", "evidence_id": "cul-width",
                     "field_id": "cul-width", "unit": "m"}},
        {"scope_id": "c30-body-g2", "op": "set_note", "payload": "ghi chú đã sửa"},
        {"scope_id": "c30-body-g2", "op": "set_dot_ids", "payload": ["dot-4", "dot-5"]},
    ]
    out = takeoff.edit_lines(run_dir, good)
    assert [p["op"] for p in out["preview"]] == ["set_role", "set_note", "set_dot_ids"]
    assert out["preview"][0]["after"]["roles"]["height"]["evidence_id"] == "cul-width"
    assert out["new_hash"] == summary_hash(_lines_json(run_dir))

    after = {g["scope_id"]: summary_hash(g) for g in _lines_json(run_dir)["groups"]}
    assert after["c30-body-g1"] != before["c30-body-g1"]
    assert after["c30-body-g2"] != before["c30-body-g2"]
    assert _lines_json(run_dir)["groups"][1]["dot_ids"] == ["dot-4", "dot-5"]

    assert takeoff.edit_lines(
        run_dir, [{"scope_id": "c30-body-g2", "op": "drop", "payload": None}]
    )["preview"][0]["op"] == "drop"
    assert [g["scope_id"] for g in _lines_json(run_dir)["groups"]] == ["c30-body-g1"]


#: ONE grid evidence with three cells — the D-14 multi-field shape PDF-05 tables
#: use: an approved license covers cell-L/cell-W, cell-X is extract-confirmed on
#: the same evidence and off that list.
_GRID_CELLS = (("cell-L", "5.5"), ("cell-W", "2.0"), ("cell-X", "9.9"))


def _grid_operand_license(run_dir, eid="grid-c30", licensed=("cell-L", "cell-W")):
    """Add a token-valid D-14 multi-field license to an existing culvert run.

    The grid record stores all three cells and is extract-confirmed as a whole;
    the culvert_operand row licenses ``licensed`` only and its persisted view is
    written through culvert.operand_view(..., field_ids=[...]) exactly as the
    Phase 09 approve path does — so the list the takeoff must hash is the STORED
    license, never a one-field rebuild of the bound field (CR-01, D-14)."""
    from kcs_core import culvert
    from kcs_core.profile import summary_hash

    run_dir = Path(run_dir)
    record = {
        "evidence_id": eid,
        "cells": [
            {
                "id": fid,
                "raw": value,
                "value": value,
                "locator": {"page": 0, "bbox": ["1", "1", "2", "2"]},
            }
            for fid, value in _GRID_CELLS
        ],
        "status": "proposed",
    }
    _write_json(run_dir / "culvert" / "grids" / f"{eid}.json", record)
    _write_json(
        run_dir / "culvert" / "conventions" / f"{eid}.json",
        {
            "region_id": eid,
            "columns": [{"column_id": "col-1", "unit": "unknown", "examples": []}],
            "status": "proposed",
        },
    )
    view = culvert.operand_view(run_dir, eid, field_ids=list(licensed))
    culvert.write_operand_view(run_dir, view)
    rows = _approvals(run_dir)
    rows.append(
        {
            "gate": "culvert_extract",
            "evidence_id": eid,
            "field_ids": [fid for fid, _ in _GRID_CELLS],
            "summary_hash": summary_hash(record),
            "approved": True,
            "reviewer": RV,
        }
    )
    rows.append(
        {
            "gate": "culvert_operand",
            "evidence_id": eid,
            "field_ids": list(view["field_ids"]),
            "summary_hash": summary_hash(view),
            "approved": True,
            "reviewer": RV,
        }
    )
    _write_json(run_dir / "approvals.json", rows)
    return run_dir


def test_cul01_multifield_grid_license(tmp_path):
    """A token-valid D-14 multi-field (grid) license licenses the takeoff binding
    of a LISTED cell, while an extract-confirmed cell off that list never enters a
    formula: length binds grid-c30/cell-L under the caller-supplied role name
    (D-01), the licensed-but-unbound cell-W is not consumed on its own, and
    cell-X — extract-confirmed yet unlicensed — resolves operand_not_approved
    naming the license (CUL-01, D-01, D-14, CR-01)."""
    from kcs_core import ops, takeoff

    run_dir = _grid_operand_license(_culvert_run(tmp_path))
    binding = _binding(
        "c30-body-g1",
        formula="len_area",
        roles={
            "length": {"evidence_id": "grid-c30", "field_id": "cell-L", "unit": "m"},
            "area": {
                "evidence_id": "cul-height",
                "field_id": "cul-height",
                "unit": "m2",
            },
        },
        dot_ids=["dot-1"],
    )
    assert ops.op_culvert_takeoff_propose(str(run_dir), [binding])["status"] == "ok"
    env = ops.op_culvert_takeoff_compute(str(run_dir))
    assert env["status"] == "ok", env
    line = env["data"]["canonical_payload"]["lines"][0]
    assert line["formula"] == "len_area"
    # the role names are the CALLER's keys, never the bound field id (D-01)
    assert set(line["roles"]) == {"length", "area"}
    # the full-precision Decimal string product 5.5 x 2.0, never a float
    assert line["raw"] == "11.00"
    assert {r.get("field_id") for r in line["roles"].values()} == {
        "cell-L",
        "cul-height",
    }

    licensed = takeoff.resolve_operand(
        run_dir, {"evidence_id": "grid-c30", "field_id": "cell-L"}, role="length"
    )
    assert licensed["state"] == "ok", licensed
    assert licensed["value"] == "5.5"
    assert licensed["role"] == "length"

    unlicensed = takeoff.resolve_operand(
        run_dir, {"evidence_id": "grid-c30", "field_id": "cell-X"}, role="length"
    )
    assert unlicensed["state"] == "operand_not_approved", unlicensed
    assert "cell-X" in unlicensed["reason"]
    assert "license" in unlicensed["reason"]
    assert "D-14" in unlicensed["reason"]


# ---------------------------------------------------------------------------
# CUL-02: thượng/hạ lưu are two items; a note is never a factor (11-02)
# ---------------------------------------------------------------------------


def test_cul02_both_ends_note_is_not_a_factor(tmp_path):
    """A "cả 2 đầu" note stays note text with its locator: thượng lưu and hạ lưu
    are two separate line items, never one line × 2, and an end-scoped group
    without a thuong|ha token is refused (CUL-02, D-04, T-11-05)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    locator = {
        "source": "templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4.pdf",
        "page": 3,
        "space": "unrotated_mediabox",
        "bbox": ["10", "10", "20", "20"],
    }
    bindings = [
        _binding("c25-headwall-thuong", material="C25", component="headwall",
                 end="thuong", note="cả 2 đầu", locator=locator),
        _binding("c25-headwall-ha", material="C25", component="headwall",
                 end="ha", note="cả 2 đầu (x2)", locator=locator),
    ]
    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert [line["scope_id"] for line in results["lines"]] == [
        "c25-headwall-thuong",
        "c25-headwall-ha",
    ]
    thuong, ha = results["lines"]
    assert (thuong["note"], ha["note"]) == ("cả 2 đầu", "cả 2 đầu (x2)")
    assert thuong["locator"] == ha["locator"] == locator
    # one single-end computation each: a note text is storage, so neither the
    # text nor the "(x2)" in it is a factor (D-04, T-11-05)
    assert thuong["raw"] == ha["raw"] == C30_RAW
    assert set(thuong["roles"]) == set(ha["roles"])

    # an end-scoped C25 headwall group must name its end: no silent single line
    refused = ops.op_culvert_takeoff_propose(
        str(run_dir),
        [_binding("c25-headwall", material="C25", component="headwall", end=None)],
    )
    assert refused["status"] == "error", refused
    assert any("thuong" in e for e in refused["errors"]), refused


def test_cul02_one_end_missing_stays_pending(tmp_path):
    """Only one end approved leaves the other end missing_operand — pending, not
    doubled and never a 0 in the total (CUL-02, D-04, T-11-06)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    bindings = [
        _binding("c25-headwall-ha", material="C25", component="headwall", end="ha"),
        _binding(
            "c25-headwall-thuong",
            material="C25",
            component="headwall",
            end="thuong",
            roles={
                "length": {"evidence_id": "cul-none", "field_id": "cul-none", "unit": "m"},
                "width": {"evidence_id": "cul-width", "field_id": "cul-width", "unit": "m"},
                "height": {"evidence_id": "cul-height", "field_id": "cul-height", "unit": "m"},
                "member_count": {
                    "evidence_id": "cul-member_count",
                    "field_id": "cul-member_count",
                    "unit": "cai",
                },
            },
        ),
    ]
    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    pending = next(
        line for line in results["lines"] if line["scope_id"] == "c25-headwall-thuong"
    )
    assert pending["status"] == "missing_operand"
    assert pending["raw"] is None and pending["displayed"] is None
    assert "reason" in pending and pending["reason"]
    # the end that IS complete is computed once: not doubled and the pending end
    # is omitted from the total rather than added as 0 (T-11-06)
    assert results["totals"]["m3"] == C30_RAW


# ---------------------------------------------------------------------------
# CUL-03: materials keep their own identity (11-02)
# ---------------------------------------------------------------------------


def test_cul03_materials_separate_by_identity(tmp_path):
    """C16 gia cố, C8 lót and đá dăm đệm sharing the lining scope keyword are
    still three material lines with their own m³ formula: the shared evidence
    bucket is never the material of a line (CUL-03, D-16)."""
    from kcs_core import ops, takeoff

    run_dir = _culvert_run(tmp_path)
    bindings = [
        _binding("c16-lining-thuong", material="C16", component="lining", end="thuong"),
        _binding("c8-lining-g1", material="C8 lót", component="lining"),
        _binding("da-dam-lining-g1", material="đá dăm đệm", component="lining"),
    ]
    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert [line["material"] for line in results["lines"]] == [
        "C16",
        "C8 lót",
        "đá dăm đệm",
    ]
    assert len({line["scope_id"] for line in results["lines"]}) == 3
    assert all(line["component"] == "lining" for line in results["lines"])
    assert all(line["unit"] == "m3" and line["formula"] in takeoff.FORMULAS
               for line in results["lines"])
    # the lining bucket is evidence grouping: it never becomes a material, and a
    # shared bucket never merges three unlike materials into one line (CUL-03)
    assert "SCOPE_COMPONENTS" not in _takeoff_code(takeoff)
    assert not hasattr(takeoff, "SCOPE_COMPONENTS")


# ---------------------------------------------------------------------------
# CUL-04/CUL-05: steel length, variants, approved kg/m table (11-03)
# ---------------------------------------------------------------------------


def _steel_binding(scope_id, bar_count="bar_count", cutting_length="cutting_length", **over) -> dict:
    """One steel line for one mark: the three approved roles of ``steel_len``
    plus the mark/diameter IDENTITY (never a factor, D-05)."""
    return _binding(
        scope_id,
        formula="steel_len",
        roles={
            "bar_count": {
                "evidence_id": f"cul-{bar_count}",
                "field_id": f"cul-{bar_count}",
                "unit": "cai",
            },
            "cutting_length": {
                "evidence_id": f"cul-{cutting_length}",
                "field_id": f"cul-{cutting_length}",
                "unit": "m",
            },
            "member_count": {
                "evidence_id": "cul-member_count",
                "field_id": "cul-member_count",
                "unit": "cai",
            },
        },
        material="CB300-V",
        component="body",
        mark="16",
        diameter="16",
        **over,
    )


#: One steel mark (10 thanh × 5.5 m × 3 cấu kiện) and a second cutting length.
_STEEL_VALUES = {
    "bar_count": "10",
    "cutting_length": "5.5",
    "member_count": "3",
    "bar_count_b": "6",
    "cutting_length_b": "3.2",
}


def test_cul04_steel_length_and_variant_split(tmp_path):
    """Steel length is the Decimal product of the three approved roles —
    bar_count × cutting_length × member_count per mark per component, with the
    mark and diameter as IDENTITY — and two approved cutting lengths for one mark
    become two child lines each with its own length and bar count: never one
    averaged line and never a filled-in missing operand (CUL-04, D-05, D-06)."""
    from kcs_core import ops, takeoff

    run_dir = _culvert_run(tmp_path, dict(_STEEL_VALUES))
    bindings = [
        _steel_binding("thep-d16-than-v1"),
        _steel_binding("thep-d16-than-v2", "bar_count_b", "cutting_length_b"),
        _steel_binding(
            "thep-d16-than-v3",
            cutting_length="khong-co-that",
            note="thiếu chiều dài cắt: chờ, không điền số",
        ),
    ]
    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    lines = {line["scope_id"]: line for line in results["lines"]}
    assert set(lines) == {"thep-d16-than-v1", "thep-d16-than-v2", "thep-d16-than-v3"}
    # D-06: each variant keeps its OWN length × its OWN bar count (no average)
    assert lines["thep-d16-than-v1"]["raw"] == "165.0"
    assert lines["thep-d16-than-v2"]["raw"] == "57.6"
    assert lines["thep-d16-than-v3"]["status"] == "missing_operand"
    assert lines["thep-d16-than-v3"]["raw"] is None
    assert lines["thep-d16-than-v3"]["displayed"] is None
    # D-05: the mark and the diameter ride the line as identity, not as a factor
    assert lines["thep-d16-than-v1"]["mark"] == "16"
    assert lines["thep-d16-than-v1"]["diameter"] == "16"
    assert set(lines["thep-d16-than-v1"]["roles"]) == set(
        takeoff.FORMULAS["steel_len"][0]
    )


def test_cul04_no_lap_or_waste_inference(tmp_path):
    """No lap length, hook, waste percentage, stock-bar count or purchase
    quantity is added to a steel line — the computed length is the geometric
    product of the three approved roles and nothing else (CUL-04, D-05/D-06,
    T-11-06)."""
    from kcs_core import ops, takeoff

    code = _takeoff_code(takeoff).casefold()
    for forbidden in ("lap_length", "waste", "roundup", "11.7", "stock_length"):
        assert forbidden not in code, forbidden

    run_dir = _culvert_run(tmp_path, dict(_STEEL_VALUES))
    assert ops.op_culvert_takeoff_propose(
        str(run_dir), [_steel_binding("thep-d16-than-v1")]
    )["status"] == "ok"
    line = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"][
        "lines"
    ][0]
    assert line["raw"] == "165.0"
    names = " ".join(line).casefold()
    for forbidden in ("lap", "hook", "waste", "stock", "purchase", "dat_hang"):
        assert forbidden not in names, forbidden
    assert set(line["roles"]) == set(takeoff.FORMULAS["steel_len"][0])


def test_cul05_mass_with_approved_table(tmp_path):
    """kg = the line's total length × the APPROVED kg/m row for that diameter;
    the diameter summary shows the kg quantity with tấn as a display of that
    same kg — one displayed unit never creates a second amount to add
    (CUL-05, D-07, D-08)."""
    from decimal import Decimal

    from kcs_core import ops

    run_dir = _culvert_run(tmp_path, dict(_STEEL_VALUES))
    kgm = [
        {"diameter": "16", "kg_per_m": "1.578", "source": {"sheet": "KL thep", "address": "W4"}}
    ]
    assert ops.op_culvert_rule_propose(str(run_dir), "kgm", rules=json.dumps(kgm))["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "kgm", RV)["status"] == "ok"
    rounding = [
        {"unit": "m", "step": "line", "places": 2, "mode": "ROUND_HALF_UP",
         "basis": {"sheet": "KL thep", "address": "M4", "note": "caller override (D-13)"},
         "examples": [{"raw": "165.0"}]},
    ]
    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(rounding)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    assert ops.op_culvert_takeoff_propose(
        str(run_dir), [_steel_binding("thep-d16-than-v1")]
    )["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    line = results["lines"][0]
    assert line["status"] == "ok"
    assert line["raw"] == "165.0"
    assert line["displayed"] == "165.00"
    assert line["diameter"] == "16"
    assert line["kg_per_m"] == "1.578"
    assert line["kg"] == "260.3700"
    assert _buckets(results["totals"]) == {"m": "165.0"}
    mass = results["mass"]
    assert mass["kg"] == "260.3700"
    assert mass["by_diameter"][0]["diameter"] == "16"
    assert mass["by_diameter"][0]["length_m"] == "165.0"
    assert mass["by_diameter"][0]["kg_per_m"] == "1.578"
    assert mass["by_diameter"][0]["kg"] == "260.3700"
    # D-08: tấn is a DISPLAY of the same kg (÷1000), never a second addend
    assert Decimal(mass["tan"]) == Decimal(mass["kg"]) / Decimal(1000)
    assert Decimal(mass["tan"]) != Decimal(mass["kg"])


def test_cul05_missing_table_reports_missing_mass(tmp_path):
    """Without a token_valid kg/m row for the line's diameter the steel line
    reports missing_mass with the LENGTH only — no kg key, no tấn, never a
    fabricated 0 and no empty mass summary (CUL-05, D-07, T-11-06)."""
    from kcs_core import ops, takeoff

    assert "missing_mass" in takeoff.LINE_STATUS
    run_dir = _culvert_run(tmp_path, dict(_STEEL_VALUES))
    assert ops.op_culvert_takeoff_propose(
        str(run_dir), [_steel_binding("thep-d16-than-v1")]
    )["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    line = results["lines"][0]
    assert line["status"] == "missing_mass"
    assert line["raw"] == "165.0"
    assert line["displayed"] is None
    assert "kg" not in line and "kg_per_m" not in line
    assert results["mass"] is None
    assert results["totals"] is None
    assert results["missing_rule"] == "kgm"

    # an approved table with no row for THIS diameter is the same state: the
    # engineer's table never invents a row (CUL-05, D-07)
    kgm = [
        {"diameter": "20", "kg_per_m": "2.466", "source": {"sheet": "KL thep", "address": "W5"}}
    ]
    assert ops.op_culvert_rule_propose(str(run_dir), "kgm", rules=json.dumps(kgm))["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "kgm", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert results["lines"][0]["status"] == "missing_mass"
    assert "kg" not in results["lines"][0]
    assert results["mass"] is None


#: The persisted xlsx cell records the D-07 discovery reads: a diameter token in
#: one column of a row with the kg/m value in the next (KM122 W4:X17 is a lead,
#: never a literal — RESEARCH A5/Pitfall 8).
_KGM_CELLS = [
    {"id": "bbbbbbbb-x-KL thep-W4", "sheet": "KL thep", "address": "W4", "raw": "D16", "value": None},
    {"id": "bbbbbbbb-x-KL thep-X4", "sheet": "KL thep", "address": "X4", "raw": None, "value": "1.578"},
    {"id": "bbbbbbbb-x-KL thep-W5", "sheet": "KL thep", "address": "W5", "raw": "20", "value": None},
    {"id": "bbbbbbbb-x-KL thep-X5", "sheet": "KL thep", "address": "X5", "raw": None, "value": "2.466"},
]


def _kgm_evidence(run_dir) -> Path:
    return _write_json(
        Path(run_dir) / "culvert" / "xlsx" / "bbbbbbbb-KL thep.json",
        {
            "source": "<synthetic>",
            "sha256": "b" * 64,
            "sheet": "KL thep",
            "excerpt": "per-cell data excerpt (not an Excel screenshot; D-08)",
            "cells": _KGM_CELLS,
        },
    )


def _kgm_json(run_dir) -> dict:
    return json.loads(
        (Path(run_dir) / "culvert" / "rules" / "kgm.json").read_text(encoding="utf-8")
    )


def test_cul05_discover_kgm_from_persisted_cells(tmp_path):
    """D-07 discovery pairs a diameter cell with its numeric neighbour in the
    PERSISTED evidence store only — never openpyxl, never the source workbook —
    and writes rules/kgm.json as a PROPOSAL with source locators: a table sitting
    in the dossier is never an approval, and an empty survey invents no row
    (CUL-05, D-07, T-11-10)."""
    from kcs_core import ops, takeoff

    run_dir = _culvert_run(tmp_path, dict(_STEEL_VALUES))
    _kgm_evidence(run_dir)
    assert takeoff.discover_kgm(run_dir)["status"] == "proposed"
    stored = _kgm_json(run_dir)
    assert stored["kind"] == "kgm"
    assert stored["status"] == "proposed"
    assert [(r["diameter"], r["kg_per_m"]) for r in stored["rules"]] == [
        ("16", "1.578"),
        ("20", "2.466"),
    ]
    assert stored["rules"][0]["locator"] == {
        "sheet": "KL thep",
        "address": "X4",
        "diameter_address": "W4",
    }
    assert stored["source_locators"] == [
        {"sheet": "KL thep", "address": "X4", "file_sha": "b" * 64},
        {"sheet": "KL thep", "address": "X5", "file_sha": "b" * 64},
    ]
    assert not [row for row in _approvals(run_dir) if row.get("gate") == "culvert_rule"]

    # the discovered table is not usable for mass until the engineer approves it
    assert ops.op_culvert_takeoff_propose(
        str(run_dir), [_steel_binding("thep-d16-than-v1")]
    )["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert results["lines"][0]["status"] == "missing_mass"
    assert results["mass"] is None

    # the diameter→kg/m table lives in the dossier, never in the module
    code = _takeoff_code(takeoff)
    for literal in ("1.578", "2.466", "0.888", "7.85"):
        assert literal not in code, literal

    # an empty survey is a proposal with NO row: nothing is invented (D-07)
    empty_run = _culvert_run(tmp_path, dict(_STEEL_VALUES))
    assert takeoff.discover_kgm(empty_run)["rules"] == []
    empty = _kgm_json(empty_run)
    assert empty["kind"] == "kgm"
    assert empty["status"] == "proposed"
    assert empty["rules"] == [] and empty["conflicts"] == []
    assert empty["source_locators"] == []
    assert empty["basis"]["candidate_count"] == 0


# ---------------------------------------------------------------------------
# CUL-06: joints keep their native unit; conversion only with an approved rule
# ---------------------------------------------------------------------------

#: The approved joint operands: what ONE joint of each catalog entry uses, and
#: the APPROVED number of joints — never n_đốt-1 and never a number read off a
#: joint type name (CUL-06, D-09).
_JOINT_VALUES = {
    "unit_volume": "1.2",
    "count": "6",
    "unit_volume_b": "3.0",
    "unit_volume_c": "2.5",
}

#: The joints this group counts, listed by position so the count can be checked
#: against the group's own member ids (D-09).
_JOINT_MEMBERS = ["moi-1", "moi-2", "moi-3", "moi-4", "moi-5", "moi-6"]


def _joint_binding(
    scope_id,
    unit_volume="unit_volume",
    count="count",
    unit="m",
    joint_type="waterstop",
    quy_cach="WS-200",
    member_ids=None,
    **over,
) -> dict:
    """One joint material line: ONE catalog entry per joint × the APPROVED joint
    count, with the joints listed by id. ``joint_type`` and ``quy_cach`` are
    IDENTITY — a different makeup or a different quy cách is a different line
    (CUL-06, D-09, D-10)."""
    return _binding(
        scope_id,
        formula="group_count",
        roles={
            "unit_volume": {
                "evidence_id": f"cul-{unit_volume}",
                "field_id": f"cul-{unit_volume}",
                "unit": unit,
            },
            "count": {
                "evidence_id": f"cul-{count}",
                "field_id": f"cul-{count}",
                "unit": "cai",
            },
        },
        material=joint_type,
        component="joint",
        joint_type=joint_type,
        quy_cach=quy_cach,
        member_ids=list(_JOINT_MEMBERS) if member_ids is None else list(member_ids),
        unit=unit,
        **over,
    )


def _conversion_row(
    applies_to, from_unit="m", to_unit="mm", factor="1000", address="K6"
) -> dict:
    """One run-scoped conversion row: the factor carries its own source basis and
    the explicit list of lines/quy cách it may be reused on. A row that does not
    name a line never reaches it (D-11, D-12)."""
    return {
        "from_unit": from_unit,
        "to_unit": to_unit,
        "factor": factor,
        "basis": {
            "sheet": "KL mối nối",
            "address": address,
            "note": "caller-approved factor with its source (D-11)",
        },
        "applies_to": list(applies_to),
        "examples": [{"from": "7.2", "to": "7200"}],
    }


#: The approved conversion table of the tracer: one row, one named line.
_JOINT_CONVERSION = [_conversion_row(["moi-noi-waterstop"])]


def _rounding_rows(units: dict) -> list[dict]:
    """One approved per-unit/per-step rounding row per unit the fixture uses: a
    unit with no row leaves its line unrounded and the totals absent (D-13)."""
    return [
        {
            "unit": unit,
            "step": "line",
            "places": places,
            "mode": "ROUND_HALF_UP",
            "basis": {
                "sheet": "KL.BT C30",
                "address": "F5",
                "note": "caller override (D-13)",
            },
            "examples": [{"raw": "0"}],
        }
        for unit, places in units.items()
    ]


def test_cul06_joint_native_units_and_conversion(tmp_path):
    """One joint type is one catalog entry × the APPROVED joint count in the
    source unit, with the joints listed by id; a second joint type is a second
    line; and only after approving a conversion row that names this line does the
    SAME row also show the converted quantity with the factor and its locator —
    a second display, never a second addend (CUL-06, D-09, D-11, D-12)."""
    from kcs_core import ops, takeoff

    assert "conversion" in takeoff.RULE_KINDS
    assert "purchase" in takeoff.RULE_KINDS

    run_dir = _culvert_run(tmp_path, dict(_JOINT_VALUES))
    bindings = [
        _joint_binding("moi-noi-waterstop"),
        _joint_binding(
            "moi-noi-bitum",
            unit="kg",
            unit_volume="unit_volume_c",
            joint_type="bitum",
            quy_cach="BT-1",
        ),
    ]
    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    groups = _lines_json(run_dir)["groups"]
    # two joint TYPES are two lines: a type name never merges two makeups (D-09)
    assert [g["scope_id"] for g in groups] == ["moi-noi-waterstop", "moi-noi-bitum"]
    waterstop = groups[0]
    assert waterstop["component"] == "joint"
    assert waterstop["joint_type"] == "waterstop"
    assert waterstop["quy_cach"] == "WS-200"
    assert waterstop["member_ids"] == _JOINT_MEMBERS
    assert waterstop["unit"] == "m"  # verbatim, copied off the unit_volume operand

    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(_rounding_rows({"m": 3, "kg": 2}))
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"

    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    lines = {line["scope_id"]: line for line in results["lines"]}
    ws = lines["moi-noi-waterstop"]
    assert ws["formula"] == "group_count"
    assert ws["unit"] == ws["unit_native"] == "m"
    assert ws["qty_native"] == "7.2"  # 1.2 m per joint × 6 joints
    assert ws["member_ids"] == _JOINT_MEMBERS
    # the count is the APPROVED operand — never n_đốt-1, never the type name
    assert ws["roles"]["count"]["value"] == "6"
    assert ws["roles"]["count"]["evidence_id"] == "cul-count"
    assert ws["roles"]["count"]["value"] != str(len(ws["dot_ids"]) - 1)
    assert lines["moi-noi-bitum"]["unit_native"] == "kg"
    assert "qty_converted" not in ws  # no APPROVED conversion row yet (D-11)

    assert ops.op_culvert_rule_propose(
        str(run_dir), "conversion", rules=json.dumps(_JOINT_CONVERSION)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "conversion", RV)["status"] == "ok"
    after = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    ws = {line["scope_id"]: line for line in after["lines"]}["moi-noi-waterstop"]
    assert ws["qty_native"] == "7.2"  # the source quantity is untouched
    assert ws["qty_converted"] == "7200.0"
    assert ws["unit_converted"] == "mm"
    assert ws["conversion_rule"]["factor"] == "1000"
    assert ws["conversion_rule"]["locator"]["address"] == "K6"
    # the conversion is a second DISPLAY of one line: totals stay native, and
    # they carry the full-precision Decimal the arithmetic produced (D-11)
    assert _buckets(after["totals"]) == {"m": "7.2", "kg": "15.0"}
    assert "mm" not in after["totals"]


def test_cul06_conversion_conflict_and_native_buckets(tmp_path):
    """One diameter with two quy cách stays two lines; totals bucket per NATIVE
    unit so unlike units are never added together; an unapproved table, a row
    that does not name the line, and two rows that both name it all leave the
    native quantity standing — a factor is never guessed and never silently
    picked (CUL-06, D-10, D-11, D-12, T-11-01)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path, {**_CULVERT_OPERANDS, **_JOINT_VALUES})
    # an empty conversion table is a PROPOSAL with no row: nothing converts
    assert ops.op_culvert_rule_propose(str(run_dir), "conversion")["status"] == "ok"
    stored = json.loads(
        (Path(run_dir) / "culvert" / "rules" / "conversion.json").read_text(encoding="utf-8")
    )
    assert stored["rules"] == []
    assert stored["status"] == "proposed"

    bindings = [
        _binding("c30-body-g1"),
        # D-10: ONE diameter, two cutting lengths — two quy cách, two lines
        _joint_binding("moi-noi-ong-v1", joint_type="ong", quy_cach="D42x6.0", diameter="42"),
        _joint_binding(
            "moi-noi-ong-v2",
            unit_volume="unit_volume_b",
            joint_type="ong",
            quy_cach="D42x3.2",
            diameter="42",
        ),
        _joint_binding(
            "moi-noi-bcn",
            unit="kg",
            unit_volume="unit_volume_c",
            joint_type="bcn",
            quy_cach="BCN-1",
        ),
    ]
    assert ops.op_culvert_takeoff_propose(str(run_dir), bindings)["status"] == "ok"
    groups = _lines_json(run_dir)["groups"]
    assert [g["scope_id"] for g in groups] == [
        "c30-body-g1",
        "moi-noi-ong-v1",
        "moi-noi-ong-v2",
        "moi-noi-bcn",
    ]
    assert [g["diameter"] for g in groups[1:3]] == ["42", "42"]  # one diameter
    assert [g["quy_cach"] for g in groups[1:3]] == ["D42x6.0", "D42x3.2"]  # two specs

    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(_rounding_rows({"m3": 3, "m": 3, "kg": 2}))
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"

    def compute() -> dict:
        return ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]

    def approve_conversion(rows) -> None:
        assert ops.op_culvert_rule_propose(
            str(run_dir), "conversion", rules=json.dumps(rows)
        )["status"] == "ok"
        assert ops.op_culvert_rule_approve(str(run_dir), "conversion", RV)["status"] == "ok"

    def by_scope() -> dict:
        return {line["scope_id"]: line for line in compute()["lines"]}

    # a table that is proposed but not approved converts nothing (D-11)
    results = compute()
    lines = {line["scope_id"]: line for line in results["lines"]}
    assert "qty_converted" not in lines["moi-noi-ong-v1"]
    assert lines["moi-noi-ong-v1"]["qty_native"] == "7.2"
    assert lines["moi-noi-ong-v1"]["unit_native"] == "m"
    assert lines["moi-noi-bcn"]["unit_native"] == "kg"
    # unlike native units are separate buckets, never summed into one total (D-10)
    assert _buckets(results["totals"]) == {"m3": "66.000", "m": "25.2", "kg": "15.0"}

    # a row that names v1 only: v2's quy cách is not in its applies_to list, and
    # the kg line's unit is not its from_unit — both keep the native quantity
    approve_conversion([_conversion_row(["moi-noi-ong-v1"])])
    lines = by_scope()
    assert lines["moi-noi-ong-v1"]["qty_converted"] == "7200.0"
    assert lines["moi-noi-ong-v1"]["unit_converted"] == "mm"
    assert "qty_converted" not in lines["moi-noi-ong-v2"]
    assert "qty_converted" not in lines["moi-noi-bcn"]
    # the converted figure is not a fourth bucket and not a second addend (D-11)
    assert _buckets(compute()["totals"]) == {"m3": "66.000", "m": "25.2", "kg": "15.0"}

    # the reuse scope may also be the quy cách itself (D-12)
    approve_conversion([_conversion_row(["D42x3.2"])])
    lines = by_scope()
    assert lines["moi-noi-ong-v2"]["qty_converted"] == "18000.0"
    assert "qty_converted" not in lines["moi-noi-ong-v1"]

    # two rows both naming the line: nothing is converted and the conflict is
    # named — no silent pick, no averaged factor (D-12)
    approve_conversion(
        [
            _conversion_row(["moi-noi-ong-v1"]),
            _conversion_row(["D42x6.0"], to_unit="cm", factor="100", address="K7"),
        ]
    )
    results = compute()
    v1 = {line["scope_id"]: line for line in results["lines"]}["moi-noi-ong-v1"]
    assert v1["qty_native"] == "7.2"
    assert v1["status"] == "ok"
    assert "qty_converted" not in v1
    assert "1000" in v1["conversion_conflict"]
    assert "100" in v1["conversion_conflict"]
    assert _buckets(results["totals"]) == {"m3": "66.000", "m": "25.2", "kg": "15.0"}

    # a matching row that carries no source basis is a factor the engineer cannot
    # check: it is never applied, and the missing source is named (D-11, T-11-01)
    approve_conversion([{**_conversion_row(["moi-noi-ong-v1"]), "basis": None}])
    v1 = by_scope()["moi-noi-ong-v1"]
    assert v1["qty_native"] == "7.2"
    assert "qty_converted" not in v1
    assert "basis" in v1["conversion_conflict"]


def test_cul06_purchase_qty_is_not_takeoff(tmp_path):
    """A procurement/order number (ROUNDUP bars, ordered metres) never replaces
    the geometric takeoff quantity: a purchase, stock or order role is refused
    outright, a formula outside FORMULAS is refused the same way, and the joint
    line still carries the group_count native quantity (CUL-06, D-10, T-11-06,
    Pitfall 7)."""
    from kcs_core import ops, takeoff

    # no procurement quantity is a named formula, and neither is a ROUNDUP rule
    assert "roundup" not in " ".join(takeoff.FORMULAS).casefold()
    for forbidden in ("dat_hang", "đặt hàng"):
        assert forbidden not in " ".join(takeoff.FORMULAS), forbidden

    run_dir = _culvert_run(tmp_path, dict(_JOINT_VALUES))
    assert ops.op_culvert_takeoff_propose(
        str(run_dir), [_joint_binding("moi-noi-waterstop")]
    )["status"] == "ok"
    before = _lines_json(run_dir)

    for role in ("purchase_qty", "stock_qty", "order_qty"):
        binding = _joint_binding("moi-noi-mua-hang")
        binding["roles"][role] = {
            "evidence_id": "cul-count",
            "field_id": "cul-count",
            "unit": "cai",
        }
        env = ops.op_culvert_takeoff_propose(str(run_dir), [binding])
        assert env["status"] == "error", env
        assert any(role in e for e in env["errors"]), env
    # a refused proposal writes nothing: the proposed list is untouched (D-11)
    assert _lines_json(run_dir) == before

    # a formula outside the closed registry is refused the same way, never
    # mapped onto a nearest name (CUL-01)
    bars = _joint_binding("moi-noi-dat-hang")
    bars["formula"] = "roundup_bars"
    env = ops.op_culvert_takeoff_propose(str(run_dir), [bars])
    assert env["status"] == "error", env
    assert any("roundup_bars" in e for e in env["errors"]), env
    assert _lines_json(run_dir) == before

    # the takeoff qty stays the native group_count quantity: 1.2 m per joint x
    # the 6 APPROVED joints, never a ROUNDUP of those metres into bars or pipes
    line = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"][
        "lines"
    ][0]
    assert line["formula"] == "group_count"
    assert line["qty_native"] == "7.2"
    assert line["roles"]["count"]["value"] == "6"


# ---------------------------------------------------------------------------
# CUL-07: rounding is a per-unit/per-step approved table (tracer + 11-05)
# ---------------------------------------------------------------------------


def test_cul07_per_unit_rounding_rules(tmp_path):
    """Each unit/step row is applied on its own: one unit's places/mode never
    stands in for another, and a unit with no row stays unrounded (CUL-07,
    D-13, T-11-04)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(run_dir), BINDINGS)["status"] == "ok"
    rules = [
        {"unit": "m3", "step": "line", "places": 3, "mode": "ROUND_HALF_UP",
         "basis": {"sheet": "KL", "address": "F5"}, "examples": [{"raw": C30_RAW}]},
        {"unit": "m", "step": "line", "places": 2, "mode": "ROUND_HALF_UP",
         "basis": {"sheet": "KL", "address": "C5"}, "examples": [{"raw": "5.50"}]},
    ]
    assert ops.op_culvert_rule_propose(str(run_dir), "rounding", rules=json.dumps(rules))["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert results["lines"][0]["displayed"] == "66.000"
    assert isinstance(results["lines"][0]["displayed"], str)

    # a second line in ANOTHER unit (a count x a metre length, D-11) takes THAT
    # unit's row: the m3 row's 3 places never stand in for m's 2 (D-13), and the
    # m bucket has no approved total row so it is NAMED rather than borrowing
    # the m3 total row
    assert ops.op_culvert_takeoff_propose(
        str(run_dir),
        BINDINGS
        + [
            _binding(
                "c30-chieu-dai-g1",
                formula="group_count",
                roles={
                    "unit_volume": {
                        "evidence_id": "cul-length",
                        "field_id": "cul-length",
                        "unit": "m",
                    },
                    "count": {
                        "evidence_id": "cul-member_count",
                        "field_id": "cul-member_count",
                        "unit": "cai",
                    },
                },
                dot_ids=["dot-1"],
            )
        ],
    )["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert [line["displayed"] for line in results["lines"]] == ["66.000", "16.50"]
    assert isinstance(results["lines"][1]["displayed"], str)
    assert results["totals"]["total_of_displayed"]["m"]["value"] == "16.50"
    # neither unit has an approved (unit, step total) row, so neither gets a
    # rule total and both are NAMED instead of one borrowing the other's row
    assert results["totals"]["missing_total_rule"] == ["m", "m3"]


def test_cul07_preview_unrounded_when_rule_pending(tmp_path):
    """Operands and formula confirmed but the rounding rule still pending shows
    full-precision Decimal strings flagged chưa chốt, names the missing rule and
    writes no culvert_takeoff row (CUL-07, D-14)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(run_dir), BINDINGS)["status"] == "ok"
    env = ops.op_culvert_takeoff_compute(str(run_dir))
    assert env["status"] == "ok", env
    results = env["data"]["canonical_payload"]
    assert results["status"] == "preview_unrounded"
    assert results["chua_chot"] is True
    assert results["missing_rule"] == "rounding"
    line = results["lines"][0]
    assert line["status"] == "preview_unrounded"
    assert line["raw"] == C30_RAW
    assert isinstance(line["raw"], str)
    assert line["displayed"] is None
    assert results["totals"] is None
    assert not [r for r in _approvals(run_dir) if r.get("gate") == "culvert_takeoff"]


def test_cul07_rounding_survey_proposes_candidates(tmp_path):
    """D-13: discover_rounding surveys the PERSISTED evidence store and emits
    candidate {unit, step, basis, examples} rows — never a places/mode — with
    both conflicting formats kept; the caller --rules JSON is an override; an
    empty survey stays proposed/pending (CUL-07, D-13, T-11-04)."""
    from kcs_core import ops, takeoff

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(run_dir), BINDINGS)["status"] == "ok"
    _write_xlsx_evidence(run_dir)
    rows = takeoff.discover_rounding(run_dir)
    assert rows, "the persisted xlsx store must yield candidates (D-13)"
    for row in rows:
        assert set(row) == {"unit", "step", "basis", "examples"}, row
        assert "places" not in row and "mode" not in row
        assert "number_format" in row["basis"]
        assert all("raw" in e and "rounded" not in e for e in row["examples"])
    assert any(r["unit"] == "m3" and r["step"] == "line" for r in rows)
    assert any(r["step"] == "total" for r in rows)
    formats = [r["basis"]["number_format"] for r in rows if r["unit"] == "m3" and r["step"] == "line"]
    assert len(formats) >= 2 and len(set(formats)) >= 2  # both kept, no winner

    env = ops.op_culvert_rule_propose(str(run_dir), "rounding")
    assert env["status"] == "ok", env
    stored = json.loads(
        (Path(run_dir) / "culvert" / "rules" / "rounding.json").read_text(encoding="utf-8")
    )
    assert stored["status"] == "proposed"
    assert stored["rules"] == rows
    assert all("places" not in r and "mode" not in r for r in stored["rules"])

    override = ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )
    assert override["status"] == "ok", override
    stored = json.loads(
        (Path(run_dir) / "culvert" / "rules" / "rounding.json").read_text(encoding="utf-8")
    )
    assert stored["rules"] == ROUNDING_OVERRIDE
    assert stored["rules"][0]["places"] == 3

    # an empty survey never invents a places/mode: rules [] and preview stays
    empty = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(empty), BINDINGS)["status"] == "ok"
    empty_env = ops.op_culvert_rule_propose(str(empty), "rounding")
    assert empty_env["status"] == "ok", empty_env
    empty_stored = json.loads(
        (Path(empty) / "culvert" / "rules" / "rounding.json").read_text(encoding="utf-8")
    )
    assert empty_stored["rules"] == []
    empty_results = ops.op_culvert_takeoff_compute(str(empty))["data"]["canonical_payload"]
    assert empty_results["status"] == "preview_unrounded"

    # after approving the override table the same operands become quantized
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert results["status"] == "ok"
    assert results["lines"][0]["displayed"] == "66.000"


def test_doc05_purchase_survey_never_invents_a_default(tmp_path):
    """DOC-05 / D-07: the purchase rule kind is surveyed from the PERSISTED run
    evidence and proposes candidates — it never fills a basis, a waste
    percentage, a stock length or a rounding mode, and the proposal rides the
    survey checkpoint rather than reporting caller-supplied rules."""
    from kcs_core import ops, takeoff

    run_dir = _culvert_run(tmp_path)
    rows = takeoff.discover_purchase(run_dir)
    assert rows, "the persisted evidence store must yield candidates (D-07)"
    for row in rows:
        assert row["basis"] is None
        assert row["waste_pct"] is None
        assert row["stock_length"] is None
        assert row["stock_unit"] is None
        assert row["round_mode"] is None
        assert row["round_step"] is None
        assert row["source"], "every candidate carries its own locator (D-07)"

    env = ops.op_culvert_rule_propose(str(run_dir), "purchase")
    assert env["status"] == "ok", env
    assert "D-07 survey" in env["data"]["summary"]
    assert "caller-supplied" not in env["data"]["summary"]
    stored = json.loads(
        (Path(run_dir) / "culvert" / "rules" / "purchase.json").read_text(encoding="utf-8")
    )
    assert stored["status"] == "proposed"
    assert stored["kind"] == "purchase"
    assert stored["rules"] == rows

    # an empty survey invents nothing: rules [] and the checkpoint asks (D-07)
    empty_root = tmp_path / "empty"
    empty_root.mkdir(parents=True, exist_ok=True)
    empty = _culvert_run(empty_root)
    (Path(empty) / "culvert" / "proposals").rename(Path(empty) / "culvert" / "held")
    empty_env = ops.op_culvert_rule_propose(str(empty), "purchase")
    assert empty_env["status"] == "ok", empty_env
    empty_stored = json.loads(
        (Path(empty) / "culvert" / "rules" / "purchase.json").read_text(encoding="utf-8")
    )
    assert empty_stored["rules"] == []

    # an unknown kind is still refused, purchase did not widen the vocabulary
    assert ops.op_culvert_rule_propose(str(run_dir), "discount")["status"] == "error"


def test_cul07_two_totals_and_difference(tmp_path):
    """D-15: the rule total and the sum of displayed lines are both shown with
    their difference and a named effective total (11-05)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(run_dir), BINDINGS)["status"] == "ok"
    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    totals = results["totals"] or {}
    assert {"total_by_rule", "total_of_displayed", "difference", "effective"} <= set(totals)
    assert totals["effective"] == "total_by_rule"
    assert totals["total_by_rule"]["m3"]["rule"] == "line-sum-then-round"
    assert totals["total_of_displayed"]["m3"]["rule"] == "sum-of-rounded-lines"
    # the full-precision sum rounded by the approved (m3, step total) row (2dp)
    # beside the sum of the per-line displays (3dp), difference visible (D-15)
    assert totals["total_by_rule"]["m3"]["value"] == "66.00"
    assert totals["total_of_displayed"]["m3"]["value"] == C30_RAW
    assert totals["difference"]["m3"] == "0.000"  # exact zero, finer scale
    assert "missing_total_rule" not in totals
    # the native bucket is untouched: the pair never adds itself to a total and
    # no compensating line is appended to make the two agree
    assert _buckets(totals) == {"m3": C30_RAW}
    assert len(results["lines"]) == 1


# ---------------------------------------------------------------------------
# CUL-08: exclusions and workbook notes are never geometry
# ---------------------------------------------------------------------------


def test_cul08_exclusions_are_not_zero_and_not_summed(tmp_path):
    """M100 / móng giật cấp / foreign identity are observed_out_of_scope WITH a
    source locator: the listed identity is omitted from every material total and
    is never stored as a computed 0 (CUL-08, D-16, T-11-06)."""
    from kcs_core import ops, takeoff

    run_dir = _culvert_run(tmp_path)
    locator = {
        "source": "templates/betong-cong-km122+000/02 Khoi luong Be tong CH.xlsx",
        "sheet": "KL.BT C30",
        "address": "A14",
    }
    assert ops.op_culvert_takeoff_propose(
        str(run_dir),
        [
            _binding("c30-body-g1"),
            _binding("m100-mortar", material="M100", formula="len_area",
                     roles=PER_DOT_ROLES, dot_ids=["m100-1"]),
        ],
    )["status"] == "ok"

    items = [
        {"identity": "m100-mortar", "status": "observed_out_of_scope",
         "locator": locator, "note": "vữa M100: liệt kê ngoài phạm vi, không tính"},
        {"identity": "c25-mong-giat-cap", "status": "observed_out_of_scope",
         "locator": locator, "note": "móng giật cấp C25"},
        {"identity": "foreign-2x2x2", "status": "observed_out_of_scope",
         "locator": locator, "note": "identity nhận ra ngoài phạm vi"},
    ]
    stored = takeoff.propose_exclusions(run_dir, items)
    path = Path(run_dir) / "culvert" / "takeoff" / "exclusions.json"
    assert json.loads(path.read_text(encoding="utf-8")) == stored
    assert stored["status"] == "proposed"
    assert [i["identity"] for i in stored["items"]] == [
        "m100-mortar",
        "c25-mong-giat-cap",
        "foreign-2x2x2",
    ]
    assert all(i["locator"] == locator for i in stored["items"])
    # a listed item carries identity/status/locator/note only: there is no key a
    # quantity could ever be read from (CUL-08)
    assert all(
        set(i) == {"identity", "status", "locator", "note"} for i in stored["items"]
    )

    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert results["totals"]["m3"] == C30_RAW  # the excluded line adds nothing
    listed = next(line for line in results["lines"] if line["scope_id"] == "m100-mortar")
    assert listed["status"] == "observed_out_of_scope"
    assert listed["raw"] is None and listed["displayed"] is None
    assert listed["locator"] == locator

    # an exclusion is never a status anything can be summed from, and never a
    # listing without a source
    for bad in (
        [{"identity": "x", "status": "ok", "locator": locator}],
        [{"identity": "x", "status": "observed_out_of_scope"}],
        [{"identity": "", "status": "observed_out_of_scope", "locator": locator}],
    ):
        try:
            takeoff.propose_exclusions(run_dir, bad)
        except takeoff.TakeoffError:
            pass
        else:  # pragma: no cover - a status is not a quantity and a listing needs a source
            raise AssertionError(f"exclusion items must be refused whole: {bad}")
    assert [i["identity"] for i in json.loads(path.read_text(encoding="utf-8"))["items"]] == [
        "m100-mortar",
        "c25-mong-giat-cap",
        "foreign-2x2x2",
    ]


def test_cul08_adjustment_note_not_geometry(tmp_path):
    """A workbook adjustment literal stays adjustment_note with its locator: it
    contributes nothing to a geometry total and is never a computed 0 (CUL-08,
    D-16, T-11-06)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    locator = {
        "source": "templates/betong-cong-km122+000/02 Khoi luong Be tong CH.xlsx",
        "sheet": "KL.BT C30",
        "address": "A20",
        "note": "dòng điều chỉnh +1.5 trong workbook",
    }
    bindings = [
        _binding("c30-body-g1"),
        _binding("c30-adjustment-1", material="C30", component="unclassified",
                 formula="len_area", roles={}, status="adjustment_note",
                 locator=locator, note="dòng điều chỉnh trong workbook"),
    ]
    env = ops.op_culvert_takeoff_propose(str(run_dir), bindings)
    assert env["status"] == "ok", env

    # a caller-supplied status is a state, never a geometry line
    refused = ops.op_culvert_takeoff_propose(
        str(run_dir),
        [_binding("c30-body-g2", status="ok", dot_ids=["dot-9"])],
    )
    assert refused["status"] == "error", refused

    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    adjustment = next(
        line for line in results["lines"] if line["scope_id"] == "c30-adjustment-1"
    )
    assert adjustment["status"] == "adjustment_note"
    assert adjustment["raw"] is None and adjustment["displayed"] is None
    assert adjustment["locator"] == locator
    assert "reason" in adjustment and adjustment["reason"]
    assert results["totals"]["m3"] == C30_RAW  # the note is not geometry (D-16)


# ---------------------------------------------------------------------------
# MAP-06/RUN-02: token staleness, audit keys, pending (tracer + 11-05)
# ---------------------------------------------------------------------------


def test_stale_token_invalidates_dependent_lines(tmp_path):
    """An operand/rule edit re-hashes the persisted artifact and stale-dates
    every dependent approval (MAP-06, T-11-02)."""
    from kcs_core import ops
    from kcs_core.audit import _current_hashes, _decision_key, classify_decisions

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(run_dir), BINDINGS)["status"] == "ok"
    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    assert ops.op_culvert_takeoff_approve(str(run_dir), "c30-body-g1", RV)["status"] == "ok"

    def decision(key: str) -> str:
        """The LATEST decision for one audit key: the ledger is append-only, so
        a re-approve lands as a new row and only the last one speaks (MAP-06)."""
        history = classify_decisions(
            {"approvals": _approvals(run_dir)}, _current_hashes(Path(run_dir))
        )
        rows = [h for h in history if _decision_key("approvals", h) == key]
        assert rows, key
        return rows[-1]["decision"]

    takeoff_key = "culvert:takeoff:c30-body-g1"
    assert decision(takeoff_key) == "effective"
    assert decision("culvert:rule:rounding") == "effective"

    # a group edit rewrites lines.json: the hash moves, so the takeoff row over
    # the OLD group content is stale until the group is approved again (D-15)
    assert ops.op_culvert_takeoff_edit(
        str(run_dir),
        [{"scope_id": "c30-body-g1", "op": "set_note", "payload": "sửa đốt"}],
    )["status"] == "ok"
    assert decision(takeoff_key) == "stale"
    assert ops.op_culvert_takeoff_approve(str(run_dir), "c30-body-g1", RV)["status"] == "ok"
    assert decision(takeoff_key) == "effective"

    # and a rewritten rule table stale-dates its OWN culvert_rule row (the line
    # groups hold operand refs, not the rule, so their row is untouched)
    stored = json.loads(
        (Path(run_dir) / "culvert" / "rules" / "rounding.json").read_text(encoding="utf-8")
    )
    stored["rules"][0]["places"] = 2
    _write_json(Path(run_dir) / "culvert" / "rules" / "rounding.json", stored)
    assert decision("culvert:rule:rounding") == "stale"
    assert decision(takeoff_key) == "effective"
    results = ops.op_culvert_takeoff_compute(str(run_dir))["data"]["canonical_payload"]
    assert results["status"] == "preview_unrounded"
    assert results["missing_rule"] == "rounding"


def test_new_gates_classify_in_audit(tmp_path):
    """culvert_rule and culvert_takeoff rows classify effective under
    culvert:rule:{kind} / culvert:takeoff:{scope_id}, never as areas:confirm
    (MAP-06, T-11-02, Pitfall 9)."""
    from kcs_core import ops
    from kcs_core.audit import _current_hashes, _decision_key, classify_decisions

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(run_dir), BINDINGS)["status"] == "ok"
    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    assert ops.op_culvert_takeoff_approve(str(run_dir), "c30-body-g1", RV)["status"] == "ok"

    history = classify_decisions({"approvals": _approvals(run_dir)}, _current_hashes(Path(run_dir)))
    rule_row = next(h for h in history if h.get("gate") == "culvert_rule")
    assert _decision_key("approvals", rule_row) == "culvert:rule:rounding"
    assert rule_row["decision"] == "effective", rule_row
    takeoff_row = next(h for h in history if h.get("gate") == "culvert_takeoff")
    assert _decision_key("approvals", takeoff_row) == "culvert:takeoff:c30-body-g1"
    assert takeoff_row["decision"] == "effective", takeoff_row
    assert all(
        not _decision_key("approvals", h).startswith("areas:confirm") for h in history
    )


def test_convention_units_rewrites_and_stales(tmp_path):
    """set_convention_units rewrites the stored table with a before/after
    preview and stale-dates the convention/operand/takeoff tokens (11-05,
    MAP-06, T-11-02)."""
    from kcs_core import ops
    from kcs_core.profile import token_valid

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_convention_propose(str(run_dir), "cul-length")["status"] == "ok"
    conv_path = Path(run_dir) / "culvert" / "conventions" / "cul-length.json"
    proposed = conv_path.read_bytes()
    assert ops.op_culvert_convention_approve(str(run_dir), "cul-length", RV)["status"] == "ok"
    # the approve hashes the stored table and rewrites nothing (D-13)
    assert conv_path.read_bytes() == proposed
    ledger = _approvals(run_dir)

    env = ops.op_culvert_convention_units(str(run_dir), "cul-length", "m")
    assert env["status"] == "ok", env
    assert env["data"]["new"]["columns"][0]["unit"] == "m"
    # an edit is not an approval: no ledger row is appended (D-11, MAP-06)
    assert _approvals(run_dir) == ledger
    stored = json.loads(conv_path.read_text(encoding="utf-8"))
    assert stored["columns"][0]["unit"] == "m"
    assert env["data"]["preview"][0]["before"] == "unknown"
    assert env["data"]["preview"][0]["after"] == "m"

    # the stored table moved: the row approved a moment ago no longer matches
    # today's content, and the operand gate closes with it until the engineer
    # re-approves the convention (MAP-06, Pitfall 4, PDF-06)
    old_conv = json.loads(proposed.decode("utf-8"))
    assert any(
        token_valid(r, old_conv)
        for r in _approvals(run_dir)
        if r.get("gate") == "culvert_convention"
    )
    assert not any(
        token_valid(r, stored)
        for r in _approvals(run_dir)
        if r.get("gate") == "culvert_convention"
    )
    closed = ops.op_culvert_operand_approve(
        str(run_dir), "cul-length", RV, field_ids=["cul-length"]
    )
    assert closed["status"] == "error", closed
    assert any("convention" in e.lower() for e in closed["errors"]), closed

    # the explicit {column_id, unit} form, and the closed CONVENTION_UNITS set:
    # an unknown unit or column is refused whole and the file stays as it was
    env = ops.op_culvert_convention_units(
        str(run_dir), "cul-length", json.dumps([{"column_id": "col-1", "unit": "m3"}])
    )
    assert env["status"] == "ok", env
    assert env["data"]["new"]["columns"][0]["unit"] == "m3"
    keep = conv_path.read_bytes()
    for bad in (
        "sào",
        json.dumps([{"column_id": "col-1", "unit": "mét"}]),
        json.dumps([{"column_id": "col-9", "unit": "m"}]),
    ):
        refused = ops.op_culvert_convention_units(str(run_dir), "cul-length", bad)
        assert refused["status"] == "error", refused
        assert conv_path.read_bytes() == keep  # nothing written (D-13)


def test_pending_lists_rule_and_takeoff_gates(tmp_path):
    """op_pending lists the culvert_rule kind and the culvert_takeoff scope_id
    for an unapproved artifact and drops them once approved (D-13, D-16)."""
    from kcs_core import ops

    run_dir = _culvert_run(tmp_path)
    assert ops.op_culvert_takeoff_propose(str(run_dir), BINDINGS)["status"] == "ok"
    assert ops.op_culvert_rule_propose(
        str(run_dir), "rounding", rules=json.dumps(ROUNDING_OVERRIDE)
    )["status"] == "ok"
    env = ops.op_pending(str(run_dir))
    items = env["data"]["pending"]
    assert any(i.get("gate") == "culvert_rule" and i.get("kind") == "rounding" for i in items), items
    assert any(
        i.get("gate") == "culvert_takeoff" and i.get("scope_id") == "c30-body-g1"
        for i in items
    ), items

    assert ops.op_culvert_rule_approve(str(run_dir), "rounding", RV)["status"] == "ok"
    assert ops.op_culvert_takeoff_approve(str(run_dir), "c30-body-g1", RV)["status"] == "ok"
    after = ops.op_pending(str(run_dir))["data"]["pending"]
    assert not [i for i in after if i.get("gate") == "culvert_rule"]
    assert not [i for i in after if i.get("gate") == "culvert_takeoff"]
