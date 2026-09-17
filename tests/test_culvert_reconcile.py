"""Phase 12 Wave 0: culvert BVTC-takeoff reconciliation (REC-01..REC-03,
D-01..D-04, D-13, D-15).

Every import of `kcs_core.culvert_reconcile` and of the later
`op_culvert_reconcile_*` / `op_culvert_reference_*` ops lives INSIDE a test
body so pytest collection succeeds while those modules/ops are still unwritten
(Nyquist Wave 0, the same discipline as tests/test_culvert_takeoff.py). The
three tracer bodies (two sides + difference, pairing is a proposal, a missing
side is null) and the culvert-domain audit discriminator go green in 12-01
Task 2; adjustment/group-approve/exclusion and the reference set stay RED until
the plans that own them. No body is `xfail` — a body that cannot pass yet still
imports and calls the intended API.

Fixtures are in-test synthetic run dirs written under runs/ + run/culvert/ with
synthetic quantities only (10 and 12). Live `templates/` files are NEVER
expected answers and no KM122 digit appears here (D-13, RESEARCH A8). Run with
PYTHONUTF8=1 (Vietnamese identifiers).
"""

import json
from pathlib import Path

import pytest

RV = "Tran Thi Lan"

#: The default synthetic BVTC identity: material + component + unit + scope
#: (D-01). Never a value, never a filename.
_BODY = {
    "material": "C30",
    "component": "body",
    "unit": "m3",
    "scope_ids": ["c30-body-g1"],
}


# ---------------------------------------------------------------------------
# in-test fixtures (never read templates/ as answers)
# ---------------------------------------------------------------------------


def _write_json(path: Path, payload) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _bvtc_cell(cell_id, binding, value, address="D4", conflict_group=None):
    cell = {
        "id": cell_id,
        "sheet": "KL",
        "address": address,
        "locator": {"sheet": "KL", "address": address},
        "raw": value,
        "value": value,
        "formula": None,
        "cached": None,
        "operands": [],
        "issue": None,
        "binding": dict(binding),
    }
    if conflict_group is not None:
        cell["conflict_group"] = conflict_group
    return cell


def _takeoff_line(
    scope_id, material, component, unit, qty, status="ok", rollup=None, roles=None
):
    return {
        "scope_id": scope_id,
        "material": material,
        "component": component,
        "end": None,
        "mark": "",
        "diameter": "",
        "joint_type": "",
        "quy_cach": "",
        "dot_ids": [],
        "member_ids": [],
        "formula": "rect_lwh_n",
        "roles": dict(roles or {}),
        "parts": [],
        "note": "",
        "locator": {"kind": "synthetic"},
        "rollup": rollup,
        "unit": unit,
        "raw": qty,
        "displayed": qty,
        "status": status,
        "qty_native": qty,
        "unit_native": unit,
    }


def _culvert_run(tmp_path, cells=None, lines=None, source_name="cul.pdf") -> Path:
    """A synthetic culvert run with a persisted BVTC cell artifact and a
    persisted takeoff results.json (REC-01 inputs).

    The helper never imports kcs_core.culvert_reconcile: Wave 0 collection stays
    green while the module is unwritten. `cells`/`lines` default to the tracer
    pair (BVTC 10 against takeoff qty_native 12). `source_name` only renames the
    recorded source file — never a fixture knob for the numbers (REC-03)."""
    from kcs_core.run import start_run

    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    src = tmp_path / source_name
    src.write_bytes(b"%PDF-1.4 synthetic culvert reconcile source (test fixture)\n")
    run_dir = start_run(tmp_path, [src])
    if cells is None:
        cells = [_bvtc_cell(f"{'a' * 8}-x-KL-D4", _BODY, "10")]
    if lines is None:
        lines = [_takeoff_line("c30-body-g1", "C30", "body", "m3", "12")]
    _write_json(
        run_dir / "culvert" / "xlsx" / f"{'a' * 8}-KL.json",
        {
            "source": str(src),
            "sha256": "a" * 64,
            "sheet": "KL",
            "excerpt": "per-cell data excerpt (synthetic)",
            "cells": cells,
        },
    )
    _write_json(
        run_dir / "culvert" / "takeoff" / "results.json",
        {
            "status": "ok",
            "chua_chot": False,
            "missing_rule": None,
            "lines": lines,
            "mass": {},
            "totals": {"m3": "12"},
            "note": "synthetic",
        },
    )
    return run_dir


def _propose(run_dir) -> dict:
    from kcs_core.culvert_reconcile import propose_rows

    return propose_rows(run_dir)


# ---------------------------------------------------------------------------
# REC-01 — two sides, exact difference, identity-keyed pairing
# ---------------------------------------------------------------------------


def test_rec01_two_sides_difference_status(tmp_path):
    """REC-01: one identity-keyed row carries BOTH sides with their own
    locators, the exact Decimal difference and a status. The takeoff side is
    COPIED from results.json qty_native byte-for-byte — never recomputed."""
    run_dir = _culvert_run(tmp_path)
    payload = _propose(run_dir)
    assert payload["status"] == "proposed"
    assert len(payload["rows"]) == 1
    row = payload["rows"][0]
    assert row["match_level"] == "line"
    assert row["bvtc"]["value"] == "10"
    source = row["bvtc"]["source"]
    assert source["kind"] == "xlsx_cell"
    assert source["sheet"] == "KL" and source["address"] == "D4"
    assert source["source_sha256"] and source["field_id"]
    stored = json.loads(
        (run_dir / "culvert" / "takeoff" / "results.json").read_text(encoding="utf-8")
    )
    assert row["takeoff"]["value"] == stored["lines"][0]["qty_native"]  # byte-for-byte
    assert row["takeoff"]["scope_id"] == "c30-body-g1"
    assert row["takeoff"]["formula"] == "rect_lwh_n"
    assert row["difference"] == "-2"  # 10 - 12, exact, never re-quantized
    assert row["status"] == "mismatch"
    assert row["unresolved"] and any("differ" in r for r in row["unresolved"])
    assert (run_dir / "culvert" / "reconcile" / "rows.json").is_file()


def test_rec01_pair_proposal(tmp_path):
    """REC-01 / D-01: pairing is a proposal keyed on IDENTITY. Two rows whose
    numbers are close but whose component/scope differ are never one pair, and
    a proposal writes no approvals.json row."""
    headwall = {
        "material": "C30",
        "component": "headwall",
        "unit": "m3",
        "scope_ids": ["c30-headwall-g1"],
    }
    run_dir = _culvert_run(
        tmp_path,
        cells=[
            _bvtc_cell(f"{'a' * 8}-x-KL-D4", _BODY, "10", address="D4"),
            _bvtc_cell(f"{'a' * 8}-x-KL-D5", headwall, "11", address="D5"),
        ],
        lines=[
            _takeoff_line("c30-body-g1", "C30", "body", "m3", "12"),
            _takeoff_line("c30-headwall-g1", "C30", "headwall", "m3", "12"),
        ],
    )
    payload = _propose(run_dir)
    assert len(payload["rows"]) == 2
    by_component = {row["component"]: row for row in payload["rows"]}
    assert set(by_component) == {"body", "headwall"}
    assert by_component["body"]["takeoff"]["scope_id"] == "c30-body-g1"
    assert by_component["headwall"]["takeoff"]["scope_id"] == "c30-headwall-g1"
    assert by_component["body"]["bvtc"]["value"] == "10"
    assert by_component["headwall"]["bvtc"]["value"] == "11"
    assert not (run_dir / "approvals.json").exists()

    # WR-04: two bound cells of ONE identity that disagree (a conflict group) are
    # a conflict, never a pair — nothing is chosen for the engineer.
    conflicting = _culvert_run(
        tmp_path / "conflict",
        cells=[
            _bvtc_cell(
                f"{'a' * 8}-x-KL-D4", _BODY, "10", address="D4", conflict_group="cg-1"
            ),
            _bvtc_cell(
                f"{'a' * 8}-x-KL-D5", _BODY, "11", address="D5", conflict_group="cg-1"
            ),
        ],
    )
    rows = _propose(conflicting)["rows"]
    assert len(rows) == 1
    assert rows[0]["status"] == "conflict"
    assert rows[0]["bvtc"]["value"] is None
    assert any("cg-1" in reason for reason in rows[0]["unresolved"])


def test_rec01_missing_side_is_none(tmp_path):
    """REC-01 / D-16: an absent BVTC side is JSON null with a named reason and
    status pending — the digit zero is never substituted for a missing side."""
    run_dir = _culvert_run(tmp_path, cells=[])
    payload = _propose(run_dir)
    assert len(payload["rows"]) == 1
    row = payload["rows"][0]
    assert row["bvtc"]["value"] is None
    assert row["bvtc"]["source"] is None
    assert row["status"] == "pending"
    assert any("BVTC" in reason for reason in row["unresolved"])
    assert row["difference"] is None  # one side missing: no subtraction, no 0


# ---------------------------------------------------------------------------
# REC-02 — group form, adjustment / exclusions (12-02 owns the bodies)
# ---------------------------------------------------------------------------


def test_rec02_group_form(tmp_path):
    """REC-02 / D-02: one BVTC total against N same-scope takeoff details is a
    group row that SAYS it is a group — `match_level: group` with the members
    listed by their own scope_id, `takeoff.value` the Decimal sum of the ok
    non-part members (a `rollup: part` child is listed, never added twice), no
    per-member BVTC value invented and no back-allocation of the total. A member
    that is not ok (WR-01) leaves the group pending with that named reason and
    neither side becomes the digit zero."""
    total = dict(_BODY, scope_ids=["c30-body-g1", "c30-body-g2", "c30-body-g3"])
    run_dir = _culvert_run(
        tmp_path,
        cells=[_bvtc_cell(f"{'a' * 8}-x-KL-D4", total, "10")],
        lines=[
            _takeoff_line("c30-body-g1", "C30", "body", "m3", "6"),
            _takeoff_line("c30-body-g2", "C30", "body", "m3", "4"),
            _takeoff_line("c30-body-g3", "C30", "body", "m3", "3", rollup="part"),
        ],
    )
    payload = _propose(run_dir)
    assert len(payload["rows"]) == 1
    row = payload["rows"][0]
    assert row["match_level"] == "group"
    assert row["bvtc"]["value"] == "10"  # the ONE BVTC total, never split
    assert row["takeoff"]["value"] == "10"  # 6 + 4; the part child is not added
    assert {m["scope_id"] for m in row["members"]} == {
        "c30-body-g1",
        "c30-body-g2",
        "c30-body-g3",
    }
    assert all("bvtc" not in member for member in row["members"])  # no invented value
    assert row["difference"] == "0"
    assert row["status"] == "ok"

    # WR-01: a member that is not ok — a parent listed before its children
    # resolves missing_operand — leaves the whole group pending with that named
    # reason, and neither side is substituted with a 0.
    partial = _culvert_run(
        tmp_path / "partial",
        cells=[_bvtc_cell(f"{'a' * 8}-x-KL-D4", total, "10")],
        lines=[
            _takeoff_line("c30-body-g1", "C30", "body", "m3", "6"),
            _takeoff_line(
                "c30-body-g2", "C30", "body", "m3", "4", status="missing_operand"
            ),
        ],
    )
    row = _propose(partial)["rows"][0]
    assert row["match_level"] == "group"
    assert row["takeoff"]["value"] is None  # never a 0
    assert row["bvtc"]["value"] == "10"
    assert row["difference"] is None
    assert row["status"] == "pending"
    assert any(
        "c30-body-g2" in reason and "missing_operand" in reason
        for reason in row["unresolved"]
    )


# ---------------------------------------------------------------------------
# REC-02 — adjustment / group approval / exclusions (12-02 owns the bodies)
# ---------------------------------------------------------------------------


def test_rec02_adjustment_isolated(tmp_path):
    """REC-02 / D-03: an adjustment is its own column with its own decision id;
    results.json and lines.json are never rewritten by it."""
    from kcs_core.ops import op_culvert_reconcile_adjust

    run_dir = _culvert_run(tmp_path)
    _propose(run_dir)
    results_before = (run_dir / "culvert" / "takeoff" / "results.json").read_bytes()
    env = op_culvert_reconcile_adjust(
        str(run_dir), "c30-body-g1", "0", "Tran Thi Lan", note="basis", role="design"
    )
    assert env["status"] == "ok"
    rows = json.loads(
        (run_dir / "culvert" / "reconcile" / "rows.json").read_text(encoding="utf-8")
    )
    assert rows["rows"][0]["adjustment"]["decision_id"]
    assert rows["rows"][0]["after_adjustment"] == "10"
    assert (run_dir / "culvert" / "takeoff" / "results.json").read_bytes() == results_before


def test_rec02_group_approve(tmp_path):
    """REC-02 / D-04: group approval hashes the group's rows; editing any member
    stale-dates the token and an unapproved member keeps the group pending."""
    from kcs_core.audit import _current_hashes, classify_decisions
    from kcs_core.culvert_reconcile import approve_group
    from kcs_core.result import write_approvals

    run_dir = _culvert_run(tmp_path)
    payload = _propose(run_dir)
    group_id = payload["rows"][0]["group_id"]
    write_approvals(run_dir, approve_group(run_dir, group_id, RV))
    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    history = classify_decisions({"approvals": ledger}, _current_hashes(run_dir))
    assert any(h.get("decision") == "effective" for h in history)


def test_rec02_exclusion_unmatched(tmp_path):
    """REC-02 / WR-05: an exclusion whose identity matched no group still
    surfaces as an unresolved row instead of disappearing behind a total."""
    from kcs_core.takeoff import propose_exclusions

    run_dir = _culvert_run(tmp_path)
    propose_exclusions(
        run_dir,
        [
            {
                "identity": "c25-mortar-nowhere",
                "status": "observed_out_of_scope",
                "locator": {"source": "synthetic", "page": 0},
                "note": "synthetic out-of-scope item",
            }
        ],
    )
    payload = _propose(run_dir)
    assert any(
        "exclusion" in reason.lower()
        for row in payload["rows"]
        for reason in row["unresolved"]
    )


# ---------------------------------------------------------------------------
# DOC-05 — purchase quantities (12-03 owns the body)
# ---------------------------------------------------------------------------

#: The approved synthetic purchase rule: ONE basis, and every decision grounded
#: (10 % loss allowance, 6-unit commercial stock length, integer ROUND_UP).
_PURCHASE_RULE = {
    "rule_id": "p1",
    "material": "C30",
    "spec": "be tong thuong pham",
    "unit": "m3",
    "basis": "takeoff",
    "waste_pct": "10",
    "stock_length": "6",
    "stock_unit": "thanh",
    "round_mode": "ROUND_UP",
    "round_step": "1",
}


def _agreed_run(tmp_path) -> Path:
    """A culvert run whose ONE reconcile row agrees on both sides, so it is
    confirmed demand (DOC-05, D-06)."""
    return _culvert_run(
        tmp_path, cells=[_bvtc_cell(f"{'a' * 8}-x-KL-D4", _BODY, "12")]
    )


def test_rec_purchase_compute(tmp_path):
    """DOC-05 / D-05/D-06/D-08: with an approved purchase rule the order quantity
    follows base, then the loss allowance, then the stock division, then the
    rounding — Decimal strings, one basis per row, contributors listed and the
    residue shown as arithmetic only; the after-adjustment column is a purchase
    base ONLY when the adjustment says so (D-03)."""
    from kcs_core.culvert_reconcile import compute_purchase, purchase_path
    from kcs_core.ops import op_culvert_purchase_compute
    from kcs_core.result import write_approvals
    from kcs_core.takeoff import approve_rule, propose_rule

    run_dir = _agreed_run(tmp_path)
    _propose(run_dir)
    before = (run_dir / "culvert" / "takeoff" / "results.json").read_bytes()

    propose_rule(run_dir, "purchase", rules=[_PURCHASE_RULE])
    write_approvals(run_dir, approve_rule(run_dir, "purchase", RV))

    payload = compute_purchase(run_dir)
    assert payload["status"] == "ok", payload["pending"]
    row = payload["rows"][0]
    assert row["status"] == "ok"
    assert row["basis"] == "takeoff"  # one basis, never mixed
    assert row["base_qty"] == "12"
    assert row["waste_pct"] == "10"
    assert row["gross_qty"] == "13.2"  # base + 10 % of base
    assert row["purchase_qty"] == "3"  # 13.2 / 6 rounded UP to whole stock units
    assert row["remainder"] == "-4.8"  # 13.2 - 3 x 6: arithmetic residue only
    assert len(row["contributors"]) == 1
    assert row["contributors"][0].startswith("rc-C30-body-")

    stored = json.loads(purchase_path(run_dir).read_text(encoding="utf-8"))
    assert stored["rows"][0]["purchase_qty"] == "3"
    # the purchase table never rewrites the takeoff result (T-12-03)
    assert (run_dir / "culvert" / "takeoff" / "results.json").read_bytes() == before

    # the CLI/MCP driver reaches the same core and reports the same row
    env = op_culvert_purchase_compute(str(run_dir))
    assert env["status"] == "ok", env
    assert env["data"]["canonical_payload"]["rows"][0]["purchase_qty"] == "3"

    # an adjustment is a purchase base ONLY under role purchase_base (D-03)
    from kcs_core.ops import op_culvert_reconcile_adjust

    assert (
        op_culvert_reconcile_adjust(
            str(run_dir), "c30-body-g1", "6", RV, role="display_only"
        )["status"]
        == "ok"
    )
    assert compute_purchase(run_dir)["rows"][0]["base_qty"] == "12"
    assert (
        op_culvert_reconcile_adjust(
            str(run_dir), "c30-body-g1", "6", RV, role="purchase_base"
        )["status"]
        == "ok"
    )
    adjusted = compute_purchase(run_dir)["rows"][0]
    assert adjusted["base_qty"] == "18"  # 12 + 6, the after-adjustment column
    assert adjusted["purchase_qty"] == "4"  # 19.8 / 6 rounded UP


def test_rec_purchase_pending_names_the_missing_field(tmp_path):
    """DOC-05 / D-07 / WR-02: a rule row that leaves a decision field unset
    leaves the purchase row pending and NAMES that field — the order quantity
    stays JSON null rather than becoming a 0 % default — and a takeoff line
    carrying a procurement role is never copied as the base."""
    from kcs_core.culvert_reconcile import compute_purchase
    from kcs_core.result import write_approvals
    from kcs_core.takeoff import approve_rule, propose_rule

    run_dir = _agreed_run(tmp_path)
    _propose(run_dir)
    propose_rule(run_dir, "purchase", rules=[{**_PURCHASE_RULE, "waste_pct": None}])
    write_approvals(run_dir, approve_rule(run_dir, "purchase", RV))
    payload = compute_purchase(run_dir)
    assert payload["status"] == "pending"
    row = payload["rows"][0]
    assert "waste_pct" in " ".join(row["unresolved"])
    assert row["purchase_qty"] is None
    assert row["remainder"] is None

    # WR-02: a line carrying purchase_qty is never the design or takeoff base
    wr02 = _culvert_run(
        tmp_path / "wr02",
        cells=[_bvtc_cell(f"{'a' * 8}-x-KL-D4", _BODY, "12")],
        lines=[
            _takeoff_line(
                "c30-body-g1",
                "C30",
                "body",
                "m3",
                "12",
                roles={"purchase_qty": "cul-purchase"},
            )
        ],
    )
    _propose(wr02)
    propose_rule(wr02, "purchase", rules=[_PURCHASE_RULE])
    write_approvals(wr02, approve_rule(wr02, "purchase", RV))
    refused = compute_purchase(wr02)
    assert refused["status"] == "pending"
    assert "procurement" in " ".join(refused["rows"][0]["unresolved"])
    assert refused["rows"][0]["purchase_qty"] is None


# ---------------------------------------------------------------------------
# REC-03 — the versioned reference set (12-04 owns the bodies)
# ---------------------------------------------------------------------------


def test_rec03_reference_preparing(tmp_path):
    """REC-03 / D-13: the reference set stays `preparing` while any mandatory
    row lacks data or a current decision, and closes only when every one has
    both; the version is recorded on the closed set."""
    from kcs_core.culvert_reconcile import reference_path
    from kcs_core.ops import op_culvert_reference_close

    run_dir = _culvert_run(tmp_path)
    _propose(run_dir)
    op_culvert_reference_close(str(run_dir), RV)
    reference = json.loads(reference_path(run_dir).read_text(encoding="utf-8"))
    assert reference["status"] == "preparing"
    assert reference["version"]


def test_rec03_not_filename_authority(tmp_path):
    """REC-03 / A7/D-13: a `_Chuan`-style filename is never authority — the
    expected value of a reference row carries its own locator and decision, and
    a preparing set is refused rather than closed off a filename."""
    from kcs_core import culvert_reconcile
    from kcs_core.culvert_reconcile import verify_reference

    source = Path(culvert_reconcile.__file__).read_text(encoding="utf-8")
    assert "_Chuan" not in source
    run_dir = _culvert_run(tmp_path)
    _propose(run_dir)
    report = verify_reference(run_dir)
    assert report["status"] == "preparing"
    assert report["rows"]


def test_rec03_reference_filename_not_authority(tmp_path):
    """REC-03 / A7 / D-13: a workbook whose stem claims to BE the standard sets no
    expected value. The expected is the bound cell's locator plus the close
    decision, so renaming the source stem — same bytes, same sha256 — leaves every
    expected byte-identical rather than adopting the name as the answer."""
    from kcs_core.culvert_reconcile import verify_reference

    plain = _culvert_run(tmp_path / "plain")
    named = _culvert_run(
        tmp_path / "standard", source_name="BVHC dao dap dot 13_Chuan.xlsx"
    )
    for run_dir in (plain, named):
        _propose(run_dir)
    left = verify_reference(plain)["rows"]
    right = verify_reference(named)["rows"]
    assert [row["expected"] for row in left] == [row["expected"] for row in right]
    assert [row["expected"] for row in right] == ["10"]
    for row in right:
        assert row["role"] == "bvtc"
        assert row["locator"]["sheet"] == "KL" and row["locator"]["address"] == "D4"
        assert row["locator"]["source_sha256"] == "a" * 64
        assert row["decision_id"] is None  # not decided yet, so not closable


def test_rec03_reference_verify_synthetic(tmp_path):
    """REC-03 / D-13: a closed set whose expected 10 is what the run displays
    verifies ok; the moment the run displays 12 the same set refuses, naming the
    row, the expected and the displayed value. Synthetic labelled values only."""
    from kcs_core import culvert_reconcile
    from kcs_core.culvert_reconcile import ReconcileError, verify_reference
    from kcs_core.result import write_approvals

    run_dir = _culvert_run(tmp_path)
    payload = _propose(run_dir)
    write_approvals(
        run_dir,
        culvert_reconcile.approve_group(run_dir, payload["rows"][0]["group_id"], RV),
    )
    closed = culvert_reconcile.close_reference(run_dir, RV)
    assert closed["gate"] == "culvert_reference" and closed["status"] == "closed"
    report = verify_reference(run_dir)
    assert report["status"] == "closed" and report["verified"] == 1

    rows = json.loads(
        (run_dir / "culvert" / "reconcile" / "rows.json").read_text(encoding="utf-8")
    )
    rows["rows"][0]["bvtc"]["value"] = "12"  # the run now displays 12
    _write_json(run_dir / "culvert" / "reconcile" / "rows.json", rows)
    with pytest.raises(ReconcileError) as err:
        verify_reference(run_dir)
    assert "expected '10'" in str(err.value)
    assert "displays '12'" in str(err.value)

    # D-13/T-12-02: the pinned source sha is re-checked too — a re-read workbook
    # under a new hash is a divergence, not a silent pass.
    rows["rows"][0]["bvtc"]["value"] = "10"
    _write_json(run_dir / "culvert" / "reconcile" / "rows.json", rows)
    artifact = run_dir / "culvert" / "xlsx" / f"{'a' * 8}-KL.json"
    stale = json.loads(artifact.read_text(encoding="utf-8"))
    stale["sha256"] = "b" * 64
    _write_json(artifact, stale)
    with pytest.raises(ReconcileError) as err:
        verify_reference(run_dir)
    assert "instead of " + "a" * 64 in str(err.value)


def test_rec03_reference_conflict_cannot_close(tmp_path):
    """REC-03 / WR-04: an identity whose bound BVTC readings disagree (a
    conflict_group) leaves the whole set preparing — an unresolved conflict is
    never an expected value, and the close names the group."""
    from kcs_core.culvert_reconcile import reference_path
    from kcs_core.ops import op_culvert_reference_close

    run_dir = _culvert_run(
        tmp_path,
        cells=[
            _bvtc_cell(
                f"{'a' * 8}-x-KL-D4", _BODY, "10", address="D4", conflict_group="cg-1"
            ),
            _bvtc_cell(
                f"{'a' * 8}-x-KL-D5", _BODY, "12", address="D5", conflict_group="cg-1"
            ),
        ],
    )
    _propose(run_dir)
    env = op_culvert_reference_close(str(run_dir), RV)
    assert env["status"] == "paused"
    reference = json.loads(reference_path(run_dir).read_text(encoding="utf-8"))
    assert reference["status"] == "preparing" and reference["version"]
    assert any("cg-1" in blocker for blocker in reference["blockers"])
    assert not (run_dir / "approvals.json").exists()


# ---------------------------------------------------------------------------
# AUD-03 — the culvert-domain audit discriminator
# ---------------------------------------------------------------------------


def test_aud03_culvert_domain_skips_golden(tmp_path):
    """AUD-03: a culvert-only run does not append the earthwork both-fixture
    golden blocker, the payload records domain culvert, and a run with tabular
    data and no culvert artefacts still demands the golden pass."""
    from kcs_core.audit import build_audit

    run_dir = _culvert_run(tmp_path)
    audit = build_audit(run_dir)
    assert audit["domain"] == "culvert"
    assert not any("golden" in reason for reason in audit["checkpoints"])
    assert any("culvert" in reason for reason in audit["checkpoints"])

    earthwork = tmp_path / "earthwork"
    earthwork.mkdir()
    _write_json(earthwork / "run.json", {"status": "active", "sources": []})
    _write_json(earthwork / "tabular.json", {"rows": []})
    audit_ew = build_audit(earthwork)
    assert audit_ew["domain"] == "earthwork"
    assert any("golden" in reason for reason in audit_ew["checkpoints"])
    assert not any("culvert" in reason for reason in audit_ew["checkpoints"])
