"""QTY-04 Wave 0 tests: nền-only remaining reconstruction, workbook mismatch
checkpoint, and signed negative overrun (D-01..D-04).

The kcs_core.reconcile module is created in 04-02; until then collection of this
module errors at import. These tests are the Nyquist contract for that module.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from kcs_core.reconcile import (
    ReconcileError,
    ReconcileMapping,
    load_k_region_areas,
    reconcile_run,
    reconcile_station,
)

FIXTURE = Path(__file__).parent / "fixtures" / "reconcile_nen_row.json"


def _mapping():
    return ReconcileMapping(
        bvtc="bvtc",
        prior_nen=["prior_dot1", "prior_dot4"],
        current_nen="current_nen",
        tong_nt="workbook_p",
        con_lai="workbook_k",
        le=["le"],
    )


def _load():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_nen_only_remaining():
    """remaining_before = BVTC - sum(prior nền); current_lot = selected k_region
    areas; remaining_after = before - current. The lề alias is never an operand
    (QTY-04, D-01, D-02, D-03)."""
    fixture = _load()
    row = reconcile_station(
        _mapping(),
        fixture["aliases"],
        fixture["selected_k_region_ids"],
        fixture["k_region_areas"],
        fixture["station"],
    )
    assert str(row.remaining_before_current) == "70"
    assert str(row.current_lot) == "15"
    assert str(row.remaining_after_current) == "55"
    # lề is excluded from every operand (D-01)
    assert "le" not in row.operands


def test_mismatch_checkpoint():
    """When the workbook Còn lại (mapped to the K-style mixed column) disagrees
    with remaining_after_current, status is mismatch and the three computed
    fields stay the reconstructed values (D-01)."""
    fixture = _load()
    row = reconcile_station(
        _mapping(),
        fixture["aliases"],
        fixture["selected_k_region_ids"],
        fixture["k_region_areas"],
        fixture["station"],
    )
    assert row.status == "mismatch"
    assert str(row.remaining_before_current) == "70"
    assert str(row.current_lot) == "15"
    assert str(row.remaining_after_current) == "55"
    assert "workbook_con_lai_mismatch" in row.checkpoints


def test_overrun_negative():
    """A current_lot larger than remaining_before keeps remaining_after signed
    negative with overrun_magnitude equal to its absolute value; status is
    overrun and the value is never clamped to zero (D-04)."""
    fixture = _load()
    k_region_areas = {"kr-30620-nen-1": "80"}
    row = reconcile_station(
        _mapping(),
        fixture["aliases"],
        ["kr-30620-nen-1"],
        k_region_areas,
        fixture["station"],
    )
    assert str(row.remaining_after_current) == "-10"
    assert str(row.overrun_magnitude) == "10"
    assert row.status == "overrun"
    assert str(row.remaining_after_current) != "0"


def test_cli_remaining(tmp_path):
    """kcs remaining writes remaining.json with Decimal-as-string fields and
    exits 0 on status ok (QTY-04, ING-06, D-13)."""
    from kcs_core.run import start_run
    from kcs_core.tabular import SeriesMapping, TabularMapping, ingest_tabular
    from kcs_cli.main import main

    src = tmp_path / "in.csv"
    src.write_text(
        "station,bvtc,prior_dot1,prior_dot4,workbook_k,workbook_p,le\n"
        "Km30+620,100,20,10,55,70,5\n",
        encoding="utf-8",
    )
    run_dir = start_run(tmp_path, [src])
    ingest_tabular(
        run_dir,
        src,
        TabularMapping(
            sheet=None,
            station_col="station",
            areas=[
                SeriesMapping("bvtc", "bvtc"),
                SeriesMapping("prior_dot1", "prior_dot1"),
                SeriesMapping("prior_dot4", "prior_dot4"),
                SeriesMapping("workbook_k", "workbook_k"),
                SeriesMapping("workbook_p", "workbook_p"),
                SeriesMapping("le", "le"),
            ],
        ),
    )
    mp = tmp_path / "map.json"
    mp.write_text(
        json.dumps(
            {
                "bvtc": "bvtc",
                "prior_nen": ["prior_dot1", "prior_dot4"],
                "current_nen": "current_nen",
                "tong_nt": "workbook_p",
                "con_lai": "workbook_k",
                "le": ["le"],
            }
        ),
        encoding="utf-8",
    )
    ka = tmp_path / "kareas.json"
    ka.write_text(json.dumps({"kr-30620-nen-1": "15"}), encoding="utf-8")
    rc = main(
        [
            "remaining",
            "--run", str(run_dir),
            "--map", str(mp),
            "--k-region", "kr-30620-nen-1",
            "--k-areas", str(ka),
        ]
    )
    assert rc == 0
    path = run_dir / "remaining.json"
    assert path.exists()
    data = json.loads(path.read_text(encoding="utf-8"))
    row0 = data["rows"][0]
    assert row0["remaining_before_current"] == "70"
    assert row0["current_lot"] == "15"
    assert row0["remaining_after_current"] == "55"


def _build_run(tmp_path, header, rows):
    """ingest a small tabular source under a fresh run; alias == column name."""
    from kcs_core.run import start_run
    from kcs_core.tabular import SeriesMapping, TabularMapping, ingest_tabular

    src = tmp_path / "in.csv"
    lines = [",".join(header)] + [",".join(str(c) for c in r) for r in rows]
    src.write_text("\n".join(lines), encoding="utf-8")
    run_dir = start_run(tmp_path, [src])
    ingest_tabular(
        run_dir,
        src,
        TabularMapping(
            sheet=None,
            station_col="station",
            areas=[SeriesMapping(a, a) for a in header if a != "station"],
        ),
    )
    return run_dir


# --- Task 1 (04-03): fail-closed mapping + selected k_region current-lot (D-03, A4) ---


def test_selected_k_regions_only(tmp_path):
    """Only the selected approved k_region IDs feed current_lot (D-03); two
    approved regions where the user picks one yield that one's area, not both."""
    run_dir = _build_run(
        tmp_path,
        ["station", "bvtc", "prior_dot1", "prior_dot4"],
        [("Km30+620", "100", "20", "10")],
    )
    areas = {
        "sections": {
            "sec-30620": {
                "kinds": {
                    "k95": {
                        "status": "approved",
                        "total": "15",
                        "components": [{"component_id": "kr-30620-nen-1", "area": "15"}],
                    },
                    "k98": {
                        "status": "approved",
                        "total": "9",
                        "components": [{"component_id": "kr-30620-nen-2", "area": "9"}],
                    },
                }
            }
        }
    }
    (run_dir / "areas.json").write_text(json.dumps(areas), encoding="utf-8")

    selected = load_k_region_areas(run_dir)
    assert selected["kr-30620-nen-1"] == Decimal("15")
    assert selected["kr-30620-nen-2"] == Decimal("9")

    mapping = ReconcileMapping(bvtc="bvtc", prior_nen=["prior_dot1", "prior_dot4"])
    rows = reconcile_run(run_dir, mapping, ["kr-30620-nen-1"])
    assert rows[0].selected_k_region_ids == ["kr-30620-nen-1"]
    assert str(rows[0].current_lot) == "15"
    assert str(rows[0].current_lot) != "24"  # the unselected k98 region is omitted


def test_mapping_rejects_le_as_operand():
    """A le alias mapped as an operand role is refused (D-01, T-04-04)."""
    mapping = ReconcileMapping(bvtc="le", prior_nen=["prior_dot1"], le=["le"])
    with pytest.raises(ReconcileError) as ei:
        reconcile_station(mapping, {"prior_dot1": "10"}, [], {}, None)
    assert "le" in str(ei.value)


def test_mapping_missing_bvtc():
    """An absent BVTC operand raises instead of becoming a zero remaining_before
    (QTY-04 empty, A4)."""
    mapping = ReconcileMapping(bvtc="bvtc", prior_nen=["prior_dot1"])
    with pytest.raises(ReconcileError) as ei:
        reconcile_station(mapping, {"prior_dot1": "10"}, [], {}, None)
    assert "BVTC" in str(ei.value)


def test_mapping_empty_bvtc_fails_closed():
    """An empty BVTC role string fails closed (A4)."""
    mapping = ReconcileMapping(bvtc="", prior_nen=[])
    with pytest.raises(ReconcileError) as ei:
        reconcile_station(mapping, {"x": "10"}, [], {}, None)
    assert "BVTC" in str(ei.value)


def test_mapping_duplicate_alias_across_roles():
    """The same alias in two roles is ambiguous and refused (A4)."""
    mapping = ReconcileMapping(bvtc="x", prior_nen=["x"])
    with pytest.raises(ReconcileError) as ei:
        reconcile_station(mapping, {"x": "10"}, [], {}, None)
    assert "ambiguous" in str(ei.value)


def test_empty_prior_nen_total():
    """An empty prior_nen list yields prior_nen_total 0 and remaining_before
    equal to BVTC (QTY-04 empty)."""
    mapping = ReconcileMapping(bvtc="bvtc", prior_nen=[])
    row = reconcile_station(mapping, {"bvtc": "70"}, [], {}, None)
    assert str(row.prior_nen_total) == "0"
    assert str(row.remaining_before_current) == "70"
    assert str(row.bvtc_nen) == "70"


# --- Task 2 (04-03): signed overrun approval + three series into compute_aea ---


def _overrun_run(tmp_path):
    """remaining_before 70, current_lot 80 -> remaining_after -10 (overrun)."""
    run_dir = _build_run(
        tmp_path,
        ["station", "bvtc", "prior_dot1"],
        [("Km30+620", "80", "10")],
    )
    mapping = ReconcileMapping(bvtc="bvtc", prior_nen=["prior_dot1"])
    return run_dir, mapping, {"kr-30620-nen-1": "80"}


def test_overrun_negative_reconcile_run(tmp_path):
    """reconcile_run keeps a signed negative remaining_after with its overrun
    magnitude, never clamped to zero (D-04)."""
    from kcs_core.reconcile import reconcile_run

    run_dir, mapping, kareas = _overrun_run(tmp_path)
    rows = reconcile_run(run_dir, mapping, ["kr-30620-nen-1"], k_region_areas=kareas)
    assert rows[0].status == "overrun"
    assert str(rows[0].remaining_after_current) == "-10"
    assert str(rows[0].overrun_magnitude) == "10"
    assert str(rows[0].remaining_after_current) != "0"


def test_overrun_refuses_finalize(tmp_path):
    """finalize=True raises until remaining_approvals.json has an approved token
    whose summary_hash matches the remaining payload (D-04, T-04-05)."""
    from kcs_core.reconcile import reconcile_run
    from kcs_core.result import write_remaining_approvals

    run_dir, mapping, kareas = _overrun_run(tmp_path)
    # paused: overrun row persists, no error
    rows = reconcile_run(run_dir, mapping, ["kr-30620-nen-1"], k_region_areas=kareas)
    assert rows[0].status == "overrun"

    with pytest.raises(ReconcileError) as ei:
        reconcile_run(run_dir, mapping, ["kr-30620-nen-1"], k_region_areas=kareas,
                      finalize=True)
    assert "overrun" in str(ei.value)

    payload_hash = json.loads(
        (run_dir / "remaining.json").read_text(encoding="utf-8")
    )["remaining_payload_hash"]
    write_remaining_approvals(
        run_dir, {"gate": "overrun", "approved": True, "summary_hash": payload_hash}
    )
    rows = reconcile_run(run_dir, mapping, ["kr-30620-nen-1"], k_region_areas=kareas,
                         finalize=True)
    assert rows[0].status == "overrun"


def test_remaining_aea(tmp_path):
    """compute_aea over remaining_after_current uses actual station differences
    and GoldenProfile.round_report only on displayed totals (QTY-02 reuse)."""
    from kcs_core.reconcile import reconcile_run

    run_dir = _build_run(
        tmp_path,
        ["station", "bvtc", "prior_dot1"],
        [("Km30+620", "80", "10"), ("Km30+640", "80", "10")],
    )
    mapping = ReconcileMapping(bvtc="bvtc", prior_nen=["prior_dot1"])
    reconcile_run(
        run_dir, mapping, ["kr-30620-nen-1"], {"kr-30620-nen-1": "15"},
        start="Km30+620", end="Km30+640",
    )
    data = json.loads((run_dir / "remaining_volume.json").read_text(encoding="utf-8"))
    # remaining_after 55 and 55 over length 20 -> 20*(55+55)/2 = 1100 full precision
    assert data["totals_full"]["remaining_after_current"] == "1100"
    assert data["totals_displayed"]["remaining_after_current"] == "1100.00"
    lengths = [i["length"] for i in data["intervals"]["remaining_after_current"]]
    assert lengths == ["20"]
