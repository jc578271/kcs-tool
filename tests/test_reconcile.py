"""QTY-04 Wave 0 tests: nền-only remaining reconstruction, workbook mismatch
checkpoint, and signed negative overrun (D-01..D-04).

The kcs_core.reconcile module is created in 04-02; until then collection of this
module errors at import. These tests are the Nyquist contract for that module.
"""

import json
from pathlib import Path

from kcs_core.reconcile import ReconcileError, ReconcileMapping, reconcile_station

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
        "Km30+620,100,20,10,55,55,5\n",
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
    assert data["remaining_before_current"] == "70"
    assert data["current_lot"] == "15"
    assert data["remaining_after_current"] == "55"
