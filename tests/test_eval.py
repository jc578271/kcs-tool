"""Phase 13 Wave 0: independent acceptance + AGY E2E contracts (EVAL-01,
EVAL-02, EVAL-03, AGY-02, RUN-02; D-01..D-16).

Every import of `kcs_core.eval` and of the later `op_eval_*` ops lives INSIDE a
test body so pytest collection succeeds while those modules/ops are still
unwritten (Nyquist Wave 0, the same discipline as tests/test_culvert_reconcile.py
and tests/test_culvert_evidence.py). `test_catalog_unlocked_accuracy_not_demonstrated`
goes green in 13-01 Task 2; the lock/gold (13-02), scorer (13-03) and
host-log/report/parity (13-04) bodies stay RED until the plans that own them. No
body is `xfail` — a body that cannot pass yet still imports and calls the
intended API.

Fixtures are in-test synthetic run dirs and in-test PDF bytes. Live `templates/`
files are NEVER expected answers, no KM122 digit is read, and no extractor
output is ever pre-filled into a gold answer cell (D-02, D-12, RESEARCH A8).
Run with PYTHONUTF8=1 (Vietnamese sheet names).
"""

import json
from pathlib import Path

RV = "Tran Thi Lan"

#: The D-10 closed label set the acceptance report may print (never a bare PASS).
D10_LABELS = {
    "not_measured",
    "cannot_score",
    "accuracy_not_demonstrated",
    "below_threshold",
    "measured_pass",
    "pending_host_evidence",
    "preparing",
}


# ---------------------------------------------------------------------------
# in-test fixtures (never read templates/ or runs/ as answers)
# ---------------------------------------------------------------------------


def _write_json(path: Path, payload) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _eval_run(tmp_path) -> Path:
    """A synthetic started run over one tiny in-test PDF.

    The helper never imports kcs_core.eval: Wave 0 collection stays green while
    the module is unwritten. Synthetic bytes only — no template, no KM122 digit.
    """
    from kcs_core.run import start_run

    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    src = tmp_path / "eval_source.pdf"
    src.write_bytes(b"%PDF-1.4 synthetic eval acceptance source (test fixture)\n")
    return start_run(tmp_path, [src])


def _recorded_source(run_dir: Path) -> Path:
    """The one recorded source path of a synthetic run (never copied)."""
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    return Path(manifest["sources"][0]["path"])


def _locked_catalog_run(tmp_path, sources=(), regions=(), group="vector") -> Path:
    """A synthetic run carrying a LOCKED catalog.json.

    Written directly rather than through 13-02's lock path so the scorer tests
    pin their own precondition (score refuses an unlocked catalog). `gold.json`
    is left to the caller — the scorer must never invent an answer (D-02).
    """
    run_dir = _eval_run(tmp_path)
    _write_json(
        run_dir / "eval" / "catalog.json",
        {
            "status": "locked",
            "version": "locked-" + "0" * 12,
            "blockers": [],
            "sources": list(sources),
            "regions": list(regions),
            "matching_rules_version": "requirements-v1.1-acceptance-contract",
            "extractor_version": "0.1.0",
            "config_version": "v1.1",
            "reviewer": RV,
            "recheck": {"reviewer": RV, "at": "2026-09-19T00:00:00+07:00"},
            "gold_sheet": "eval/gold.xlsx",
        },
    )
    return run_dir


# ---------------------------------------------------------------------------
# 13-01 tracer: no hold-out designated is an honest pending, never a pass
# ---------------------------------------------------------------------------


def test_catalog_unlocked_accuracy_not_demonstrated(tmp_path):
    """EVAL-01 / D-01 / D-09 / D-10: a catalog with no designated hold-out
    samples writes status accuracy_not_demonstrated and the op reports it PAUSED
    with a checkpoint naming D-01 — never ok, never a hundred score; and the
    acceptance report opens with the D-10 per-requirement table, writes NO PDF,
    and refuses to overwrite itself."""
    from kcs_cli import main as cli_main
    from kcs_core import eval as kcs_eval
    from kcs_core import ops

    run_dir = _eval_run(tmp_path)
    catalog = kcs_eval.prepare_catalog(run_dir)
    assert catalog["status"] == "accuracy_not_demonstrated"
    assert catalog["sources"] == []
    assert any("D-01" in b for b in catalog["blockers"])
    stored = json.loads((run_dir / "eval" / "catalog.json").read_text(encoding="utf-8"))
    assert stored["status"] == "accuracy_not_demonstrated"
    assert stored["version"].startswith("accuracy_not_demonstrated-")

    env = ops.op_eval_catalog(str(run_dir))
    assert env["status"] == "paused", env
    assert env["data"]["label"] == "accuracy_not_demonstrated"
    assert any("D-01" in cp for cp in env["checkpoints"])
    assert env["status"] != "ok"
    assert cli_main.main(["eval", "--run", str(run_dir), "--catalog"]) == 2

    # The report is the D-10 head, not a single PASS, and never a PDF (D-09).
    assert cli_main.main(["eval", "--run", str(run_dir), "--report"]) == 2
    md = run_dir / "eval" / "report.md"
    text = md.read_text(encoding="utf-8")
    first_table = next(line for line in text.splitlines() if line.startswith("|"))
    assert first_table == "| ID | Status | Evidence | Blockers |"
    assert "| EVAL-01 | accuracy_not_demonstrated |" in text
    for req in ("EVAL-02", "EVAL-03", "AGY-02", "RUN-02"):
        assert f"| {req} | not_measured |" in text
    assert "pytest" not in text.lower()  # a technical test name is not evidence (D-10)

    from openpyxl import load_workbook

    wb = load_workbook(run_dir / "eval" / "report.xlsx")
    assert wb.sheetnames == ["Trạng thái", "Điểm", "Lỗi"]
    assert [c.value for c in wb["Trạng thái"][1]] == ["ID", "Status", "Evidence", "Blockers"]
    assert [c.value for c in wb["Lỗi"][1]] == [
        "file",
        "page",
        "region",
        "error_class",
        "gold",
        "extractor_original",
        "locator_gold",
        "locator_extractor",
        "image",
    ]
    wb.close()
    assert not list((run_dir / "eval").glob("*.pdf"))  # D-09: no report PDF
    # a report is a NEW artefact: re-running against the same path is refused (D-16)
    assert ops.op_eval_report(str(run_dir))["status"] == "error"


# ---------------------------------------------------------------------------
# 13-02: designate, blank gold, D-04 recheck, source-moved fail-closed
# ---------------------------------------------------------------------------

#: A machine reading planted on the designated catalogue field — the only place
#: an extractor value could leak from into a gold answer (D-02).
PLANTED = "PLANTED-EXTRACTOR-RAW-9.99"

GOLD_HEADERS = [
    "field_id",
    "source",
    "page",
    "region",
    "value",
    "unit",
    "component",
    "notes",
]


def _designated_run(tmp_path) -> Path:
    """A synthetic run with its one recorded source DESIGNATED as a vector
    hold-out: the catalogue carries one region/field the engineer must answer."""
    from kcs_core import eval as kcs_eval

    run_dir = _eval_run(tmp_path)
    kcs_eval.designate_sources(run_dir, [_recorded_source(run_dir)], "vector")
    return run_dir


def test_gold_sheet_empty_answers(tmp_path):
    """EVAL-01 / D-02 / D-03: the gold sheet is a NEW workbook whose columns are
    exactly the engineer-facing contract and whose answer cells are EMPTY — a
    proposal raw planted on the designated catalogue field never reaches the
    saved bytes, and no extractor reading is ever a suggested answer."""
    from openpyxl import load_workbook

    from kcs_core import eval as kcs_eval

    run_dir = _eval_run(tmp_path)
    src = _recorded_source(run_dir)
    catalog = kcs_eval.designate_sources(run_dir, [src], "vector")
    assert catalog["status"] == "preparing"

    catalog_file = run_dir / "eval" / "catalog.json"
    stored = json.loads(catalog_file.read_text(encoding="utf-8"))
    stored["regions"][0]["fields"][0]["extractor_original"] = {
        "raw": PLANTED,
        "value": PLANTED,
        "locator": {"page": 1},
    }
    _write_json(catalog_file, stored)

    out = kcs_eval.write_gold_sheet(run_dir, run_dir / "eval" / "gold.xlsx")
    assert Path(out).is_file()
    assert PLANTED.encode("utf-8") not in Path(out).read_bytes()

    wb = load_workbook(Path(out))
    ws = wb[wb.sheetnames[0]]
    assert ws.title == "Phiếu đáp án"
    assert [str(c.value) for c in ws[1]] == GOLD_HEADERS
    rows = [[c.value for c in row] for row in ws.iter_rows(min_row=2)]
    assert len(rows) == 1, rows
    assert rows[0][0] == "f-1"
    assert Path(str(rows[0][1])) == src
    assert not any(rows[0][4:]), f"answer cells must be empty (D-02): {rows[0]}"
    wb.close()

    # An EMPTY answer stays unanswered through ingest — never a zero, never a
    # value the tool invented (D-02, D-03).
    kcs_eval.ingest_gold_sheet(run_dir, Path(out))
    gold = json.loads((run_dir / "eval" / "gold.json").read_text(encoding="utf-8"))
    assert [f["field_id"] for f in gold["fields"]] == ["f-1"]
    assert not gold["fields"][0]["value"]
    assert "locator" in gold["fields"][0]


def test_gold_sheet_refuses_existing_and_xlsm(tmp_path):
    """EVAL-01 / D-16 / T-13-07: a second write to the same path and a `.xlsm`
    target are both refused — a corrected gold sheet is a new versioned file and
    the KCS macro route is Excel COM, never openpyxl."""
    from kcs_core import eval as kcs_eval

    run_dir = _designated_run(tmp_path)
    out = kcs_eval.write_gold_sheet(run_dir, run_dir / "eval" / "gold.xlsx")

    for target, needle in (
        (Path(out), "already exists"),
        (run_dir / "eval" / "gold.xlsm", ".xlsm"),
    ):
        try:
            kcs_eval.write_gold_sheet(run_dir, target)
            raise AssertionError(f"{target} must be refused")
        except kcs_eval.EvalError as e:
            assert any(needle in msg for msg in e.errors), e.errors


def test_catalog_lock_hash_covers_identity(tmp_path):
    """EVAL-01 / D-01: the locked version is content-derived over sources+sha256,
    regions/fields, the matching-rules version, the extractor version, the
    config version, the reviewer and the gold content — change any of them and
    the version changes (the same set is the same version)."""
    from kcs_core import eval as kcs_eval

    run_dir = _eval_run(tmp_path)
    src = _recorded_source(run_dir)
    designated = kcs_eval.designate_sources(run_dir, [src], "vector")
    assert designated["status"] == "preparing"
    gold = kcs_eval.write_gold_sheet(run_dir, run_dir / "eval" / "gold.xlsx")
    _fill_gold(Path(gold), {"f-1": "10"})
    kcs_eval.ingest_gold_sheet(run_dir, Path(gold))
    kcs_eval.record_recheck(run_dir, RV)

    locked = kcs_eval.lock_catalog(run_dir, RV)
    assert locked["status"] == "locked"
    version = locked["version"]
    assert version.startswith("locked-")

    moved = dict(locked["sources"][0])
    moved["reviewer"] = "Nguyen Van A"
    body = {
        "sources": [moved],
        "regions": locked["regions"],
        "matching_rules_version": locked["matching_rules_version"],
        "extractor_version": locked["extractor_version"],
        "config_version": locked["config_version"],
        "reviewer": "Nguyen Van A",
        "recheck": locked["recheck"],
        "gold_sheet": locked["gold_sheet"],
    }
    from kcs_core.profile import summary_hash

    assert summary_hash(body)[:12] != version.removeprefix("locked-")


def _fill_gold(path: Path, answers: dict) -> Path:
    """Write answers into a blank gold sheet, by field_id. The engineer fills
    this from the source — never from the extractor (D-02)."""
    from openpyxl import load_workbook

    wb = load_workbook(path)
    ws = wb[wb.sheetnames[0]]
    headers = [str(c.value) for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        field_id = str(row[headers.index("field_id")].value or "")
        if field_id in answers:
            row[headers.index("value")].value = answers[field_id]
    wb.save(str(path))
    wb.close()
    return path


def test_catalog_lock_requires_recheck_and_filled_gold(tmp_path):
    """EVAL-01 / D-04 / T-13-03: filling the sheet is NOT the recheck — a lock with
    no recorded recheck, and a lock whose required answer cells are still empty,
    both raise and leave the catalogue preparing (never locked, never ok)."""
    from kcs_core import eval as kcs_eval

    run_dir = _designated_run(tmp_path)
    gold = kcs_eval.write_gold_sheet(run_dir, run_dir / "eval" / "gold.xlsx")
    kcs_eval.ingest_gold_sheet(run_dir, gold)  # ingested, still unanswered

    def _refused(needle: str) -> None:
        try:
            kcs_eval.lock_catalog(run_dir, RV)
        except kcs_eval.EvalError as e:
            assert any(needle in msg for msg in e.errors), e.errors
        else:
            raise AssertionError(f"the lock must be refused: {needle}")
        stored = json.loads((run_dir / "eval" / "catalog.json").read_text(encoding="utf-8"))
        assert stored["status"] == "preparing", stored["status"]

    _refused("D-04")  # no recheck recorded yet
    kcs_eval.record_recheck(run_dir, RV)
    _refused("empty")  # f-1 has no answer

    _fill_gold(Path(gold), {"f-1": "10"})
    kcs_eval.ingest_gold_sheet(run_dir, gold)
    locked = kcs_eval.lock_catalog(run_dir, RV)
    assert locked["status"] == "locked"
    assert locked["recheck"]["reviewer"] == RV
    # the stored lock survives a re-read only while its content still hashes to it
    assert kcs_eval.prepare_catalog(run_dir)["status"] == "locked"


def test_catalog_source_moved_locks(tmp_path):
    """EVAL-01 / D-01: a designated hold-out whose bytes move fails closed the
    same way verify_sources does (source_hash_mismatch / locked), and the stored
    sha256 is never re-baselined onto the changed file."""
    from kcs_core import eval as kcs_eval

    run_dir = _eval_run(tmp_path)
    src = _recorded_source(run_dir)
    kcs_eval.designate_sources(run_dir, [src], "vector")
    before = json.loads((run_dir / "eval" / "catalog.json").read_text(encoding="utf-8"))["sources"][
        0
    ]["sha256"]

    src.write_bytes(src.read_bytes() + b" changed\n")
    try:
        kcs_eval.lock_catalog(run_dir, RV)
        raise AssertionError("a moved hold-out source must not lock")
    except kcs_eval.EvalError as e:
        assert any("source_hash_mismatch" in msg or "hash" in msg for msg in e.errors)

    after = json.loads((run_dir / "eval" / "catalog.json").read_text(encoding="utf-8"))
    if after.get("sources"):
        assert after["sources"][0]["sha256"] == before


# ---------------------------------------------------------------------------
# 13-03: the EVAL-02 scorer
# ---------------------------------------------------------------------------

#: The recorded machine reading the engineer typed over on f-2 (D-02).
SNAPSHOT_F2 = "6"


def _locked_score_run(tmp_path, group="vector") -> Path:
    """The EVAL-02 fixture: a LOCKED catalogue holding one designated hold-out
    source with two answered critical fields, plus the extractor's PERSISTED
    proposals for them.

    `f-1` matches its answer; `f-2` carries an edited live `raw` while its
    `extractor_original` snapshot still holds the machine reading (the engineer
    typed over it, D-02); `ev-extra` is a proposal with no source field at all
    (the one-to-one error of D-13). The answers are the engineer's, never an
    extractor value (D-02), and no template or KM122 digit is read.
    """
    from kcs_core.run import sha256_file

    run_dir = _locked_catalog_run(tmp_path)
    src = _recorded_source(run_dir)
    catalog_file = run_dir / "eval" / "catalog.json"
    stored = json.loads(catalog_file.read_text(encoding="utf-8"))
    stored["sources"] = [
        {
            "path": str(src),
            "sha256": sha256_file(src),
            "file_type": "PDF",
            "group": group,
            "role": "holdout",
        }
    ]
    stored["regions"] = [
        {
            "region_id": "r-1",
            "source": str(src),
            "page": 1,
            "group": group,
            "fields": [
                {
                    "field_id": fid,
                    "source": str(src),
                    "page": 1,
                    "region": "r-1",
                    "group": group,
                    "scored": True,
                }
                for fid in ("f-1", "f-2")
            ],
        }
    ]
    _write_json(catalog_file, stored)
    _write_json(
        run_dir / "eval" / "gold.json",
        {
            "fields": [
                {
                    "field_id": fid,
                    "source": str(src),
                    "page": "1",
                    "region": "r-1",
                    "value": value,
                    "unit": "",
                    "component": "",
                    "notes": "",
                    "locator": f"{src} | page 1 | r-1",
                }
                for fid, value in (("f-1", "10"), ("f-2", "7"))
            ]
        },
    )
    locator = {
        "source": str(src),
        "page": 1,
        "space": "unrotated_mediabox",
        "bbox": ["0", "0", "10", "10"],
    }
    for evidence_id, raw, snapshot in (
        ("f-1", "10", "10"),
        ("f-2", "7", SNAPSHOT_F2),
        ("ev-extra", "9", "9"),
    ):
        _write_json(
            run_dir / "culvert" / "proposals" / f"{evidence_id}.json",
            {
                "evidence_id": evidence_id,
                "raw": raw,
                "value": raw,
                "locator": dict(locator),
                "status": "proposed",
                "extractor_original": {
                    "raw": snapshot,
                    "value": snapshot,
                    "locator": dict(locator),
                },
            },
        )
    return run_dir


def test_cannot_score_zero_denominator(tmp_path):
    """EVAL-02 / D-13: a scored group whose denominator is 0 is cannot_score with
    null exactness and coverage — never 100%."""
    from kcs_core import eval as kcs_eval

    run_dir = _locked_catalog_run(tmp_path)
    _write_json(run_dir / "eval" / "gold.json", {"fields": []})
    scores = kcs_eval.score(run_dir)
    group = scores["groups"]["vector"]
    assert group["status"] == "cannot_score"
    assert group["exactness"] is None and group["coverage"] is None
    assert group["denominator"] == "0"


def test_extractor_original_only_ignores_edits(tmp_path):
    """EVAL-02 / D-02: the scored reading is extractor_original; an edited live
    raw/value is still scored as the machine reading and counts as manual."""
    from kcs_core import eval as kcs_eval

    run_dir = _locked_score_run(tmp_path)
    scores = kcs_eval.score(run_dir)
    assert scores["manual_rate"] == "1"
    record = scores["groups"]["vector"]["records"][0]
    assert record["reading"] == record["extractor_original"]["raw"]


def test_one_to_one_extra_is_error(tmp_path):
    """EVAL-02 / D-13: matching is one-to-one; a duplicate or extra proposal is
    an error_class in the closed set and never raises coverage."""
    from kcs_core import eval as kcs_eval

    run_dir = _locked_score_run(tmp_path)
    scores = kcs_eval.score(run_dir)
    classes = {row["error_class"] for row in scores["errors"]}
    assert classes & {"extra_proposal", "duplicate_proposal"}
    assert scores["groups"]["vector"]["coverage_denominator"] >= len(scores["errors"])


def test_group_split_vector_vs_raster(tmp_path):
    """EVAL-02 / D-13 / PDF-02: vector and raster score in separate groups; a table
    read out of an embedded image is its own `table` series inside the scan group,
    so title-block label text never lifts a table score."""
    from kcs_core import eval as kcs_eval

    run_dir = _locked_score_run(tmp_path, group="scan")
    # an embedded image table: a persisted OCR grid cell beside the vector words
    rect = ["0", "0", "5", "5"]
    cell = {
        "id": "c0",
        "row": 0,
        "col": 0,
        "raw": "12",
        "value": "12",
        "locator": {"page": 1, "bbox": rect},
        "status": "ok",
    }
    _write_json(
        run_dir / "culvert" / "grids" / "g-1.json",
        {
            "grid_id": "g-1",
            "region_id": "g-1",
            # culvert.propose_grid records the source on the GRID, not the cell
            "source": str(_recorded_source(run_dir)),
            "page": 1,
            "status": "proposed",
            "cells": [cell],
            "extractor_original": {"cells": [dict(cell)], "title_row": [], "unit_row": []},
        },
    )

    scores = kcs_eval.score(run_dir)
    assert set(scores["groups"]) == {"vector", "scan"}
    scan = scores["groups"]["scan"]
    assert scan["kind"] in {"label", "table"}
    assert scan["kind"] == "label"  # the words dominate; the table stays a series
    assert scan["label"]["n_records"] == 3
    assert scan["table"]["n_records"] == 1
    assert scores["groups"]["vector"]["status"] == "cannot_score"
    assert scores["groups"]["vector"]["denominator"] == "0"


def test_manual_rate_from_raw_diff(tmp_path):
    """EVAL-02 / D-02: the manual-entry rate is the derived fact
    str(raw) != str(extractor_original.raw), with no new bookkeeping column, and a
    manual entry is not an exactness success."""
    from kcs_core import eval as kcs_eval

    # The persisted proposals matter here: an all-empty run would make this
    # derivation vacuous (`derived == [] == records`).
    run_dir = _locked_score_run(tmp_path)
    scores = kcs_eval.score(run_dir)
    records = scores["groups"]["vector"]["records"]
    derived = [r for r in records if str(r["raw"]) != str(r["extractor_original"]["raw"])]
    assert [r for r in records if r["manual"]] == derived
    assert scores["manual_rate"] == str(len(derived))
    for record in derived:
        assert record["exact"] is False


def test_thresholds_simultaneous_and(tmp_path):
    """EVAL-02 / D-13: a group passes only when exactness AND coverage both reach
    their threshold — the accompanying metrics never change that AND."""
    from kcs_core import eval as kcs_eval

    assert kcs_eval.THRESHOLDS["vector"] == {"exactness": "0.98", "coverage": "0.80"}
    assert kcs_eval.THRESHOLDS["scan"] == {"exactness": "0.95", "coverage": "0.70"}

    # coverage reaches its threshold while exactness does not: the group is
    # below_threshold, not a partial pass (the AND is simultaneous)
    run_dir = _locked_score_run(tmp_path)
    scores = kcs_eval.score(run_dir)
    group = scores["groups"]["vector"]
    assert group["coverage"] == "1"
    if group["status"] == "measured_pass":
        assert group["exactness"] >= "0.98" and group["coverage"] >= "0.80"
    else:
        assert group["status"] in {"below_threshold", "cannot_score"}


def test_score_accompanying_metrics_and_history(tmp_path):
    """EVAL-02 / D-13 / D-14 / D-16: Điểm reports the sample-size limits, the
    separate label vs table series and `gt_correct` as correct over ALL gold
    critical fields — while pass/fail still ANDs exactness with coverage only; a
    scored pass that misses a threshold stays in the append-only history and a
    gold-dispute ticket never rewrites gold.json."""
    from kcs_core import eval as kcs_eval

    run_dir = _locked_score_run(tmp_path)
    scores = kcs_eval.score(run_dir)

    limits = scores["sample_limits"]
    assert set(limits) == {
        "n_documents",
        "n_fields",
        "n_fields_per_document",
        "note",
    }
    assert limits["n_documents"] == 1
    assert limits["n_fields"] == 2
    assert "not fully independent" in limits["note"]

    group = scores["groups"]["vector"]
    # 1 exact reading of 3 non-abstain readings; both gold fields are covered;
    # exactly one reading was typed over by the engineer (D-02)
    assert group["exactness"] < "0.98"
    assert group["coverage"] == "1"
    assert group["gt_correct"] == "0.5"
    assert group["status"] == "below_threshold"
    assert group["kind"] == "label"
    assert scores["status"] == "below_threshold"
    assert scores["manual_rate"] == "1"
    assert scores["manual_share"].startswith("0.333")

    # the two reading kinds are separate series under the group; an empty series
    # cannot be scored at all
    for kind in ("label", "table"):
        assert set(group[kind]) >= {
            "status",
            "exactness",
            "coverage",
            "gt_correct",
            "n_records",
        }
    assert group["label"]["n_records"] == 3
    assert group["label"]["exactness"] == group["exactness"]
    assert group["table"]["status"] == "cannot_score"
    assert group["table"]["exactness"] is None

    # the score artefact carries the same payload as the return value
    stored = json.loads((run_dir / "eval" / "scores.json").read_text(encoding="utf-8"))
    assert stored["status"] == "below_threshold"
    assert stored["groups"]["vector"]["exactness"] == group["exactness"]

    # history is append-only: a later pass adds a row and never erases the failed
    # one (D-13, D-14)
    kcs_eval.append_score_history(run_dir, scores)
    kcs_eval.append_score_history(run_dir, {**scores, "status": "measured_pass"})
    rows = json.loads((run_dir / "eval" / "score_history.json").read_text(encoding="utf-8"))["rows"]
    assert [row["status"] for row in rows] == ["below_threshold", "measured_pass"]
    assert rows[0]["groups"]["vector"] == "below_threshold"

    # a D-16 gold-dispute ticket is appended beside the locked gold, never over it
    gold_before = (run_dir / "eval" / "gold.json").read_bytes()
    kcs_eval.append_gold_dispute(run_dir, "f-2", "đơn vị ở phiếu đáp án cần kiểm lại")
    disputes = json.loads((run_dir / "eval" / "gold_disputes.json").read_text(encoding="utf-8"))[
        "rows"
    ]
    assert [row["field_id"] for row in disputes] == ["f-2"]
    assert disputes[0]["score_version"] == scores["score_version"]
    assert (run_dir / "eval" / "gold.json").read_bytes() == gold_before


# ---------------------------------------------------------------------------
# 13-04: EVAL-03 predicate, host log, evidence links, parity table
# ---------------------------------------------------------------------------


def test_unresolved_predicate_matches_release_gate(tmp_path):
    """EVAL-03 / D-10: unresolved_critical reuses the EXISTING release gate — no
    export id stays not_measured, an unclosed reference set stays preparing, a
    real official_blocker keeps ok false and a verify_reference ReconcileError is
    never a pass."""
    from kcs_core import eval as kcs_eval

    run_dir = _eval_run(tmp_path)
    assert kcs_eval.unresolved_critical(run_dir, None)["status"] == "not_measured"
    verdict = kcs_eval.unresolved_critical(run_dir, "export-1")
    assert verdict["ok"] is False
    assert verdict["status"] in {"preparing", "not_measured"}

    # a CLOSED reference set with no blocker left is still not a pass while the
    # exported set it names cannot be produced: official_blockers owns that leg
    blocked = _eval_run(tmp_path / "blocked")
    _write_json(
        blocked / "culvert" / "reference.json",
        {"status": "closed", "version": "synthetic-1", "rows": []},
    )
    verdict = kcs_eval.unresolved_critical(blocked, "export-1")
    assert verdict["ok"] is False
    assert any("export" in blocker for blocker in verdict["blockers"]), verdict

    # a CLOSED reference set whose pinned row this run no longer displays raises
    # from the existing comparison: a first-row raise is never a measured pass
    diverging = _eval_run(tmp_path / "diverging")
    _write_json(
        diverging / "culvert" / "reference.json",
        {
            "status": "closed",
            "version": "synthetic-1",
            "rows": [{"row_id": "rc-gone", "role": "bvtc", "expected": "1"}],
        },
    )
    verdict = kcs_eval.unresolved_critical(diverging, "export-1")
    assert verdict["ok"] is False
    assert verdict["status"] != "measured_pass"
    assert any("rc-gone" in blocker for blocker in verdict["blockers"]), verdict


def test_host_log_extracts_call_mcp_tool(tmp_path):
    """AGY-02 / D-07: the host-log extractor opens the conversation DB read-only
    (sqlite mode=ro) and pulls call_mcp_tool rows — tool, arguments and the
    envelope returned — out of the printable strings of step_payload."""
    import sqlite3

    from kcs_core import eval as kcs_eval

    db = tmp_path / "conversations.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE steps (idx INTEGER PRIMARY KEY, step_payload BLOB)")
    conn.execute(
        "INSERT INTO steps (idx, step_payload) VALUES (?, ?)",
        (
            0,
            b'\x00\x01{"type":"call_mcp_tool","tool":"eval_catalog",'
            b'"arguments":{"run":"runs/x"},"envelope":{"status":"paused"}}\x02',
        ),
    )
    conn.commit()
    conn.close()
    before = db.read_bytes()

    out = Path(kcs_eval.extract_host_log(db, tmp_path / "host_log.json"))
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["extraction_kind"] == "printable_string_not_schema_stable"
    assert [row["tool"] for row in payload["rows"]] == ["eval_catalog"]
    assert db.read_bytes() == before  # read-only: never INSERT/UPDATE/DELETE


def test_host_log_reads_the_host_own_call_line(tmp_path):
    """AGY-02 / D-07: the same extractor reads the AGY conversation store's OWN
    line shape (13-RESEARCH quoted this line verbatim from a real session DB) —
    the tool name and arguments come out of the payload's printable JSON, and the
    returned envelope is the next printable object of that step."""
    import sqlite3

    from kcs_core import eval as kcs_eval

    call = (
        b'call_1739852 | call_mcp_tool | {"Arguments":{"run":"20260909-162008-agy-01-tracer"},'
        b'"ServerName":"kcs","ToolName":"host_probe","toolSummary":"Call kcs host_probe tool"}'
    )
    envelope = (
        b'{"status": "ok", "data": null, "artifacts": ["host_probe.json"], '
        b'"checkpoints": [], "errors": []}'
    )
    db = tmp_path / "conversations.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE steps (idx INTEGER PRIMARY KEY, step_payload BLOB)")
    conn.execute(
        "INSERT INTO steps (idx, step_payload) VALUES (?, ?)",
        (7, b"\x08\x80\x01" + call + b"\x12\x24" + envelope),
    )
    conn.commit()
    conn.close()

    out = Path(kcs_eval.extract_host_log(db, tmp_path / "host_log.json"))
    rows = json.loads(out.read_text(encoding="utf-8"))["rows"]
    assert [(row["idx"], row["tool"]) for row in rows] == [(7, "host_probe")]
    assert rows[0]["arguments"] == {"run": "20260909-162008-agy-01-tracer"}
    assert rows[0]["envelope"]["status"] == "ok"


def test_evidence_links_hash_match(tmp_path):
    """AGY-02 / D-07: every evidence link resolves inside the run and its recorded
    sha256 matches the bytes on disk — a link that cannot be re-hashed is a gap,
    not a silent pass."""
    from kcs_core import eval as kcs_eval
    from kcs_core.run import sha256_file

    run_dir = _eval_run(tmp_path)
    kcs_eval.prepare_catalog(run_dir)
    links = kcs_eval.evidence_links(run_dir)
    assert links, "the catalog artefact is evidence"
    assert {link["kind"] for link in links} >= {"catalog"}
    for link in links:
        path = Path(link["path"])
        assert path.is_file(), link
        assert link["sha256"] == sha256_file(path), link


def test_parity_table_names_diverging_step():
    """RUN-02 / D-08: the parity table compares step by step after the
    normalize_payload exclusions and names the FIRST diverging step; a transport
    key difference alone is not a divergence."""
    from kcs_core import eval as kcs_eval

    left = [
        {"step": 1, "name": "eval_catalog", "envelope": {"status": "paused", "errors": []}},
        {"step": 2, "name": "eval_report", "envelope": {"status": "ok", "errors": []}},
    ]
    right = [
        {
            "step": 1,
            "name": "eval_catalog",
            "envelope": {"status": "paused", "errors": [], "driver": "mcp"},
        },
        {"step": 2, "name": "eval_report", "envelope": {"status": "error", "errors": ["boom"]}},
    ]
    table = kcs_eval.parity_table(left, right)
    assert table["diverging_step"] == "eval_report"
    assert table["steps"][0]["match"] is True
    assert table["steps"][1]["match"] is False


# ---------------------------------------------------------------------------
# 13-11 Task 2 (WR-01): the D-10 AGY-02 / RUN-02 cells follow the artefacts
# ---------------------------------------------------------------------------


def test_requirement_rows_agy_from_host_log(tmp_path):
    """WR-01 / AGY-02 / D-10: the AGY-02 cell follows run/eval/host_log.json. An
    extract that exists — even one carrying ZERO call_mcp_tool rows — is
    `pending_host_evidence`, never `measured_pass`: the extract proves the host log
    was reachable, not that a live AGY case ran. A run with no extract is
    `not_measured`."""
    from kcs_core import eval as kcs_eval

    absent = _eval_run(tmp_path / "absent")
    row = next(r for r in kcs_eval.requirement_rows(absent) if r["id"] == "AGY-02")
    assert row["status"] == "not_measured", row
    assert "host_log.json" in row["evidence"], row

    empty = _eval_run(tmp_path / "empty")
    _write_json(empty / "eval" / "host_log.json", {"rows": []})
    row = next(r for r in kcs_eval.requirement_rows(empty) if r["id"] == "AGY-02")
    assert row["status"] == "pending_host_evidence", row
    assert "host_log.json" in row["evidence"], row
    assert row["status"] != "measured_pass", "an extract is never AGY-02 acceptance"

    # a real extract still does not make AGY-02 a pass: the host screenshots and
    # the live case are the missing half (13-11 Task 3)
    filled = _eval_run(tmp_path / "filled")
    _write_json(
        filled / "eval" / "host_log.json",
        {
            "extraction_kind": "printable_string_not_schema_stable",
            "db_sha256": "0" * 64,
            "rows": [{"idx": 1, "tool": "host_probe", "arguments": {}, "envelope": None}],
        },
    )
    row = next(r for r in kcs_eval.requirement_rows(filled) if r["id"] == "AGY-02")
    assert row["status"] == "pending_host_evidence", row
    assert "printable_string_not_schema_stable" in row["evidence"], row
    assert row["status"] != "measured_pass", row


def test_requirement_rows_run02_from_parity(tmp_path):
    """WR-01 / RUN-02 / D-10: the RUN-02 cell follows run/eval/parity.json, which
    op_eval_parity writes on the compared-lists path. Equal tables are
    `measured_pass`; a named divergence is `pending_host_evidence` with the
    diverging step in the blockers; no file is `not_measured`."""
    from kcs_core import eval as kcs_eval, ops

    run_dir = _eval_run(tmp_path)
    row = next(r for r in kcs_eval.requirement_rows(run_dir) if r["id"] == "RUN-02")
    assert row["status"] == "not_measured", row
    assert "parity.json" in row["evidence"], row

    (run_dir / "eval").mkdir(parents=True, exist_ok=True)
    steps = [
        {"step": 1, "name": "eval_catalog", "envelope": {"status": "paused", "errors": []}},
        {"step": 2, "name": "eval_report", "envelope": {"status": "ok", "errors": []}},
    ]
    (run_dir / "eval" / "cli_steps.json").write_text(
        json.dumps(steps, ensure_ascii=False), encoding="utf-8"
    )
    (run_dir / "eval" / "mcp_steps.json").write_text(
        json.dumps(
            [dict(steps[0]), {**steps[1], "envelope": {"status": "error", "errors": ["boom"]}}],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    diverged = ops.op_eval_parity(str(run_dir))
    assert diverged["data"]["diverging_step"] == "eval_report", diverged
    assert (run_dir / "eval" / "parity.json").is_file(), "the op persists the table"

    row = next(r for r in kcs_eval.requirement_rows(run_dir) if r["id"] == "RUN-02")
    assert row["status"] == "pending_host_evidence", row
    assert any("eval_report" in blocker for blocker in row["blockers"]), row

    # the same recorded pair once it agrees is the measured pass
    (run_dir / "eval" / "mcp_steps.json").write_text(
        json.dumps(steps, ensure_ascii=False), encoding="utf-8"
    )
    agreed = ops.op_eval_parity(str(run_dir))
    assert agreed["data"]["match"] is True, agreed
    row = next(r for r in kcs_eval.requirement_rows(run_dir) if r["id"] == "RUN-02")
    assert row["status"] == "measured_pass", row


def test_requirement_rows_run02_empty_steps_not_measured(tmp_path):
    """RUN-02 / CR-03 / D-10: two recorded step lists that are BOTH EMPTY compared
    nothing, so the D-10 RUN-02 cell stays `not_measured`. `parity_table` calls two
    empty lists a match with `n_steps` 0, and a truthy match must never override
    `n_steps` at or below 0 — neither when op_eval_parity runs on the empty pair
    nor when a planted match-true `n_steps`-0 file is read back."""
    from kcs_core import eval as kcs_eval, ops

    run_dir = _eval_run(tmp_path)
    _write_json(run_dir / "eval" / "cli_steps.json", [])
    _write_json(run_dir / "eval" / "mcp_steps.json", [])

    empty = ops.op_eval_parity(str(run_dir))
    assert empty["status"] == "paused", empty
    assert empty["status"] != "ok", empty
    assert not (run_dir / "eval" / "parity.json").exists(), (
        "an empty comparison must not persist a pass table"
    )

    row = next(r for r in kcs_eval.requirement_rows(run_dir) if r["id"] == "RUN-02")
    assert row["status"] == "not_measured", row
    assert row["status"] != "measured_pass", row

    # a planted match-true n_steps-0 table cannot print the D-10 pass cell either
    _write_json(
        run_dir / "eval" / "parity.json",
        {"match": True, "diverging_step": None, "n_steps": 0, "steps": []},
    )
    row = next(r for r in kcs_eval.requirement_rows(run_dir) if r["id"] == "RUN-02")
    assert row["status"] == "not_measured", row
    assert row["status"] != "measured_pass", row


def test_host_log_scans_forward_for_status(tmp_path):
    """AGY-02 / D-15 (apply-scan): a real host payload re-encodes Arguments between
    the call object and the returned envelope, so the envelope is the FIRST
    following object carrying a `status` key — in particular the object that sits
    between them is skipped, and the scan stays inside this step's own objects."""
    import sqlite3

    from kcs_core import eval as kcs_eval

    call = (
        b'call_1739852 | call_mcp_tool | {"Arguments":{"run":"20260909-162008-agy-01-tracer"},'
        b'"ServerName":"kcs","ToolName":"host_probe","toolSummary":"Call kcs host_probe tool"}'
    )
    re_encoded = b'{"label": "agy-01-tracer", "sources": ["runs/run-d16-uat/work/plot-30620.pdf"]}'
    envelope = (
        b'{"status": "ok", "data": null, "artifacts": ["host_probe.json"], '
        b'"checkpoints": [], "errors": []}'
    )
    db = tmp_path / "conversations.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE steps (idx INTEGER PRIMARY KEY, step_payload BLOB)")
    conn.execute(
        "INSERT INTO steps (idx, step_payload) VALUES (?, ?)",
        (7, b"\x08\x80\x01" + call + b"\x12\x24" + re_encoded + b"\x12\x24" + envelope),
    )
    conn.commit()
    conn.close()

    out = Path(kcs_eval.extract_host_log(db, tmp_path / "host_log.json"))
    rows = json.loads(out.read_text(encoding="utf-8"))["rows"]
    assert [(row["idx"], row["tool"]) for row in rows] == [(7, "host_probe")]
    assert rows[0]["arguments"] == {"run": "20260909-162008-agy-01-tracer"}
    assert rows[0]["envelope"]["status"] == "ok", rows[0]


# ---------------------------------------------------------------------------
# 13-04 Task 1: grouped error rows, region PNGs, evidence links
# ---------------------------------------------------------------------------


def _renderable_run(tmp_path) -> Path:
    """A run whose recorded source is a REAL one-page PDF (written by pymupdf),
    so the region-image writer has a document it can actually clip. A `%PDF`
    header with no xref (the other fixtures) is not renderable and is never
    asked to be."""
    import pymupdf

    from kcs_core.run import start_run

    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    src = tmp_path / "region_source.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=200, height=200)
    page.insert_text((10, 40), "Km30+087 K95", fontsize=10)
    doc.save(str(src))
    doc.close()
    return start_run(tmp_path, [src])


def test_write_region_image_new_hashed_file(tmp_path):
    """D-12 / T-13-02: a region image is a NEW PNG under the run, hash-linked and
    clipped from the recorded source — the source document is never written, and
    a second render onto the same path is refused (D-16)."""
    from kcs_core import eval as kcs_eval
    from kcs_core.run import sha256_file

    run_dir = _renderable_run(tmp_path)
    src = _recorded_source(run_dir)
    before = src.read_bytes()
    field = {
        "field_id": "f-1",
        "source": str(src),
        "page": "1",
        "locator": {"page": 1, "bbox": ["10", "10", "60", "40"]},
    }

    out = kcs_eval.write_region_image(run_dir, field)
    png = Path(out["path"])
    assert png.is_file() and png.suffix == ".png"
    assert png.parent == run_dir / "eval" / "regions"
    assert out["sha256"] == sha256_file(png)
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert src.read_bytes() == before, "the source document is never written"

    try:
        kcs_eval.write_region_image(run_dir, field)
        raise AssertionError("a second render onto the same PNG path must be refused")
    except kcs_eval.EvalError as e:
        assert any("already exists" in msg for msg in e.errors), e.errors


def test_report_error_rows_sorted_and_linked(tmp_path):
    """EVAL-02 / D-11 / D-12 / T-13-07: the report's Lỗi rows walk the scored
    errors by file, page then region, keep gold ↔ extractor_original and both
    locators per row, and link a LOCAL image path — the workbook never embeds a
    picture and the report opens with the D-10 requirement table."""
    import zipfile

    from openpyxl import load_workbook

    from kcs_core import eval as kcs_eval

    run_dir = _locked_score_run(tmp_path)
    kcs_eval.score(run_dir)
    scores_file = run_dir / "eval" / "scores.json"
    scores = json.loads(scores_file.read_text(encoding="utf-8"))
    assert scores["errors"], "the fixture scores at least one error row"
    template = scores["errors"][0]
    image = run_dir / "culvert" / "regions" / "p2.png"
    image.parent.mkdir(parents=True, exist_ok=True)
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    scores["errors"] = [
        {**template, "file": "b.pdf", "page": "3", "region": "r-9", "image": str(image)},
        {**template, "file": "a.pdf", "page": "10", "region": "r-2", "image": ""},
        {**template, "file": "a.pdf", "page": "2", "region": "r-1", "image": ""},
    ]
    _write_json(scores_file, scores)

    report = kcs_eval.write_report(run_dir)
    text = Path(report["markdown"]).read_text(encoding="utf-8")
    assert "| EVAL-01 |" in text  # the D-10 head still opens the report

    wb = load_workbook(report["workbook"])
    rows = [[c.value for c in row] for row in wb["Lỗi"].iter_rows(min_row=2)]
    wb.close()
    assert [(r[0], r[1], r[2]) for r in rows] == [
        ("a.pdf", "2", "r-1"),
        ("a.pdf", "10", "r-2"),
        ("b.pdf", "3", "r-9"),
    ]
    assert all(len(r) == 9 for r in rows), rows
    assert rows[2][8] == "culvert/regions/p2.png", rows[2][8]
    with zipfile.ZipFile(report["workbook"]) as zf:
        assert not [n for n in zf.namelist() if n.startswith("xl/media/")], (
            "an image cell is a path, never an embedded picture (D-12)"
        )


def test_report_gold_disputes_never_rewrite_gold(tmp_path):
    """D-16 / D-10: a gold-dispute ticket appears as its own report section and
    the locked gold answers are byte-identical afterwards — a ticket is a
    separate human pass, never an edit of the gold."""
    from kcs_core import eval as kcs_eval

    run_dir = _locked_score_run(tmp_path)
    kcs_eval.score(run_dir)
    kcs_eval.append_gold_dispute(run_dir, "f-2", "đơn vị ở phiếu đáp án cần kiểm lại")
    gold_before = (run_dir / "eval" / "gold.json").read_bytes()

    report = kcs_eval.write_report(run_dir)
    text = Path(report["markdown"]).read_text(encoding="utf-8")
    assert "f-2" in text and "đơn vị ở phiếu đáp án cần kiểm lại" in text
    assert (run_dir / "eval" / "gold.json").read_bytes() == gold_before


# ---------------------------------------------------------------------------
# 13-04 Task 2: the D-10 Status cells are DERIVED, never tracer leftovers
# ---------------------------------------------------------------------------


def _status_cells(report) -> dict:
    """The Status column of the report's own Trạng thái sheet, by requirement."""
    from openpyxl import load_workbook

    wb = load_workbook(report["workbook"])
    cells = {row[0].value: row[1].value for row in wb["Trạng thái"].iter_rows(min_row=2)}
    wb.close()
    return cells


def _assert_status(report, requirement: str, status: str) -> None:
    """One D-10 cell agrees on BOTH report surfaces (D-09, D-10)."""
    text = Path(report["markdown"]).read_text(encoding="utf-8")
    assert f"| {requirement} | {status} |" in text, f"{requirement} not {status} in report.md"
    assert report["requirements"][requirement] == status
    assert _status_cells(report)[requirement] == status, f"{requirement} in Trạng thái"


def test_unresolved_predicate_d10_status_from_scores_and_reference(
    tmp_path, monkeypatch
):
    """EVAL-01/02/03 / D-10: the report's Status cells are DERIVED from the run's
    own artefacts — EVAL-01 from catalog.status (an empty hold-out stays
    accuracy_not_demonstrated, a locked catalogue is measured_pass and never the
    13-01 tracer value), EVAL-02 from the score's own overall status, EVAL-03 only
    from unresolved_critical (a released id with no closed reference stays
    preparing). The whole-set release conditions belong to Phase 12's own tests,
    so the one ok-true case patches official_blockers empty: what is under test
    here is the D-10 cell, not the release gate (see
    test_unresolved_predicate_matches_release_gate for the real blockers)."""
    from kcs_core import culvert_output
    from kcs_core import eval as kcs_eval
    from kcs_core.profile import summary_hash

    # EVAL-01 empty hold-out + EVAL-02 from the score: the 13-01 tracer value of
    # EVAL-02 is not_measured, and a scored run must not keep it
    run_dir = _eval_run(tmp_path)
    assert kcs_eval.prepare_catalog(run_dir)["status"] == "accuracy_not_demonstrated"
    _write_json(
        run_dir / "eval" / "scores.json",
        {"status": "cannot_score", "groups": {}, "errors": []},
    )
    report = kcs_eval.write_report(run_dir)
    _assert_status(report, "EVAL-01", "accuracy_not_demonstrated")
    _assert_status(report, "EVAL-02", "cannot_score")
    _assert_status(report, "EVAL-03", "not_measured")  # no release decision yet

    # EVAL-01 locked -> measured_pass, never the 13-01 tracer value
    locked_run = _locked_catalog_run(tmp_path / "locked")
    _assert_status(kcs_eval.write_report(locked_run), "EVAL-01", "measured_pass")

    # a released export id with NO closed reference set stays preparing (and is
    # certainly not the tracer value): the cell leaves not_measured only after
    # the existing verify_reference call
    released_run = _eval_run(tmp_path / "released")
    _write_json(
        released_run / "approvals.json",
        [
            {
                "gate": "culvert_release",
                "approved": True,
                "canonical_payload": {"export_id": "export-1"},
            }
        ],
    )
    _assert_status(kcs_eval.write_report(released_run), "EVAL-03", "preparing")

    # a closed reference set + the step-2 decision over the staged hashes + no
    # official blocker: ok true, measured_pass on both surfaces
    ok_run = _eval_run(tmp_path / "ok")
    _write_json(
        ok_run / "culvert" / "reference.json",
        {"status": "closed", "version": "synthetic-1", "rows": []},
    )
    _write_json(
        ok_run / "approvals.json",
        [
            {
                "gate": "culvert_release",
                "approved": True,
                "canonical_payload": {"export_id": "export-1"},
                "summary_hash": summary_hash(
                    culvert_output.release_payload("export-1", {})
                ),
            }
        ],
    )
    monkeypatch.setattr(culvert_output, "official_blockers", lambda *a, **k: [])
    verdict = kcs_eval.unresolved_critical(ok_run, "export-1")
    assert verdict["ok"] is True, verdict
    assert verdict["status"] == "measured_pass"
    _assert_status(kcs_eval.write_report(ok_run), "EVAL-03", "measured_pass")

    # ...and with a REAL blocker on that same run the cell is back to preparing
    monkeypatch.undo()
    blocked_run = _eval_run(tmp_path / "blocked")
    _write_json(
        blocked_run / "culvert" / "reference.json",
        {"status": "closed", "version": "synthetic-1", "rows": []},
    )
    _assert_status(kcs_eval.write_report(blocked_run), "EVAL-03", "not_measured")


# ---------------------------------------------------------------------------
# 13-08: the scorer as a measurement instrument on REAL extractor artefacts
# (CR-01 matching, CR-02 label comparison — 13-VERIFICATION gap 2)
# ---------------------------------------------------------------------------

#: The id shape `culvert.propose_fields` writes: {sha[:8]}-p{page}-{n}. The
#: designate path names the same field `f-1`; the two identities do NOT coincide
#: on the designate -> extract path, which is exactly what CR-01 hid.
REAL_EXTRACTOR_ID = "14bcd090-p1-1"

#: A correct NON-NUMERIC reading: culvert fills `value` only for numeric tokens,
#: so the label lives in `raw` and `value` stays empty (CR-02).
LABEL_C30 = "C30"


def _real_id_score_run(tmp_path, group="vector") -> Path:
    """The CR-01/CR-02 fixture: a LOCKED catalogue whose hold-out gold is the
    designate-style `f-1` (answered `C30` from the source) beside a PERSISTED
    proposal whose evidence_id is the `{sha[:8]}-p{page}-{n}` culvert writes.

    Deliberately NOT `_locked_score_run`: that helper plants `evidence_id` equal
    to `f-1`/`f-2`, which is the identity coincidence that hid CR-01 from the
    suite. Here the only thing tying the reading to the gold row is the SOURCE and
    PAGE they share.
    """
    from kcs_core.run import sha256_file

    run_dir = _locked_catalog_run(tmp_path)
    src = _recorded_source(run_dir)
    catalog_file = run_dir / "eval" / "catalog.json"
    stored = json.loads(catalog_file.read_text(encoding="utf-8"))
    stored["sources"] = [
        {
            "path": str(src),
            "sha256": sha256_file(src),
            "file_type": "PDF",
            "group": group,
            "role": "holdout",
        }
    ]
    stored["regions"] = [
        {
            "region_id": "r-1",
            "source": str(src),
            "page": 1,
            "group": group,
            "fields": [
                {
                    "field_id": "f-1",
                    "source": str(src),
                    "page": 1,
                    "region": "r-1",
                    "group": group,
                    "scored": True,
                }
            ],
        }
    ]
    _write_json(catalog_file, stored)
    _write_json(
        run_dir / "eval" / "gold.json",
        {
            "fields": [
                {
                    "field_id": "f-1",
                    "source": str(src),
                    "page": "1",
                    "region": "r-1",
                    "value": LABEL_C30,
                    "unit": "",
                    "component": "",
                    "notes": "",
                    "locator": f"{src} | page 1 | r-1",
                }
            ]
        },
    )
    locator = {
        "source": str(src),
        "page": 1,
        "space": "unrotated_mediabox",
        "bbox": ["0", "0", "10", "10"],
    }
    _write_json(
        run_dir / "culvert" / "proposals" / f"{REAL_EXTRACTOR_ID}.json",
        {
            "evidence_id": REAL_EXTRACTOR_ID,
            "raw": LABEL_C30,
            "value": None,
            "locator": dict(locator),
            "status": "proposed",
            "extractor_original": {
                "raw": LABEL_C30,
                "value": None,
                "locator": dict(locator),
            },
        },
    )
    return run_dir


def test_score_matches_real_extractor_id(tmp_path):
    """EVAL-02 / CR-01 / D-13: a real extractor evidence_id ({sha[:8]}-p{page}-{n})
    is matched to the designate-style gold field it belongs to by SOURCE and PAGE —
    not an identity coincidence. The reading is recorded against `f-1` and covers
    it, instead of becoming a pile of unmatched extras with exactness 0."""
    from kcs_core import eval as kcs_eval

    run_dir = _real_id_score_run(tmp_path)
    scores = kcs_eval.score(run_dir)
    group = scores["groups"]["vector"]
    records = group["records"]
    assert [record["evidence_id"] for record in records] == [REAL_EXTRACTOR_ID]
    assert [record["field_id"] for record in records] == ["f-1"]
    assert "extra_proposal" not in {row["error_class"] for row in scores["errors"]}
    assert group["coverage"] == "1"
    assert group["exactness"] == "1"


def test_score_label_raw_exact_for_non_numeric(tmp_path):
    """EVAL-02 / CR-02 / D-02: the matched record is judged on the extractor's
    ORIGINAL raw — the snapshot `value` is empty for a non-numeric token, so the
    judgement falls back to `raw` and a correct C30 label is exact, never class
    `number`."""
    from kcs_core import eval as kcs_eval

    run_dir = _real_id_score_run(tmp_path)
    scores = kcs_eval.score(run_dir)
    record = scores["groups"]["vector"]["records"][0]
    assert record["field_id"] == "f-1"
    assert not record["extractor_original"]["value"]  # culvert: None for a label
    assert record["reading"] == LABEL_C30  # the judged text is the snapshot raw
    assert record["error_class"] is None
    assert record["exact"] is True
    assert record["manual"] is False
    assert scores["errors"] == []


def test_score_ignores_non_holdout_sources(tmp_path):
    """EVAL-02 / CR-01 / D-01 / T-13-08-03: a proposal whose locator source is not a
    designated hold-out path never enters the score — not as `extra_proposal`, not
    as a group record — so another document's reading (the KM122 development set)
    cannot pollute this run's measurement, nor vote on its status."""
    from kcs_core import eval as kcs_eval

    run_dir = _real_id_score_run(tmp_path)
    outsider = tmp_path / "KM122-development.pdf"
    outsider.write_bytes(b"%PDF-1.4 KM122 development corpus (never the hold-out)\n")
    locator = {
        "source": str(outsider),
        "page": 1,
        "space": "unrotated_mediabox",
        "bbox": ["0", "0", "10", "10"],
    }
    _write_json(
        run_dir / "culvert" / "proposals" / "deadbeef-p1-1.json",
        {
            "evidence_id": "deadbeef-p1-1",
            "raw": "99",
            "value": "99",
            "locator": dict(locator),
            "status": "proposed",
            "extractor_original": {"raw": "99", "value": "99", "locator": dict(locator)},
        },
    )

    scores = kcs_eval.score(run_dir)
    assert [record["evidence_id"] for record in scores["groups"]["vector"]["records"]] == [
        REAL_EXTRACTOR_ID
    ]
    assert all(row["file"] != str(outsider) for row in scores["errors"]), scores["errors"]
    assert scores["groups"]["vector"]["exactness"] == "1"


def test_score_groups_without_gold_do_not_vote(tmp_path):
    """EVAL-02 / D-13 / CR-01: only groups that HAVE gold fields are scored, so a
    gold-empty pile of extras cannot set overall `cannot_score` while the measured
    group would otherwise pass — and a group that has gold and no reading at all is
    still scored (coverage 0 / n_gold), never silently skipped out of the verdict."""
    from kcs_core import eval as kcs_eval
    from kcs_core.run import sha256_file

    run_dir = _real_id_score_run(tmp_path)
    scan_src = tmp_path / "eval_scan_source.pdf"
    scan_src.write_bytes(b"%PDF-1.4 synthetic scan hold-out (test fixture)\n")
    catalog_file = run_dir / "eval" / "catalog.json"
    stored = json.loads(catalog_file.read_text(encoding="utf-8"))
    stored["sources"].append(
        {
            "path": str(scan_src),
            "sha256": sha256_file(scan_src),
            "file_type": "PDF",
            "group": "scan",
            "role": "holdout",
        }
    )
    _write_json(catalog_file, stored)

    cell = {
        "id": "c0",
        "row": 0,
        "col": 0,
        "raw": "12",
        "value": "12",
        "locator": {
            "source": str(scan_src),
            "page": 1,
            "space": "unrotated_mediabox",
            "bbox": ["0", "0", "5", "5"],
        },
        "status": "ok",
    }
    _write_json(
        run_dir / "culvert" / "grids" / "g-1.json",
        {
            "grid_id": "g-1",
            "region_id": "g-1",
            "source": str(scan_src),
            "page": 1,
            "status": "proposed",
            "cells": [cell],
            "extractor_original": {"cells": [dict(cell)], "title_row": [], "unit_row": []},
        },
    )

    scores = kcs_eval.score(run_dir)
    assert scores["groups"]["scan"]["n_gold"] == 0
    assert scores["groups"]["scan"]["records"], "the hold-out extras pile is still reported"
    assert scores["groups"]["scan"]["status"] == "cannot_score"
    assert scores["groups"]["vector"]["status"] == "measured_pass"
    assert scores["status"] == "measured_pass"

    # a group that HAS gold and NO reading is still scored (coverage 0 / n_gold):
    # dropping it from the verdict would let the unmeasured group pass by omission
    (run_dir / "culvert" / "grids" / "g-1.json").unlink()
    stored = json.loads(catalog_file.read_text(encoding="utf-8"))
    stored["regions"].append(
        {
            "region_id": "r-2",
            "source": str(scan_src),
            "page": 1,
            "group": "scan",
            "fields": [
                {
                    "field_id": "f-2",
                    "source": str(scan_src),
                    "page": 1,
                    "region": "r-2",
                    "group": "scan",
                    "scored": True,
                }
            ],
        }
    )
    _write_json(catalog_file, stored)
    gold_file = run_dir / "eval" / "gold.json"
    gold = json.loads(gold_file.read_text(encoding="utf-8"))
    gold["fields"].append(
        {
            "field_id": "f-2",
            "source": str(scan_src),
            "page": "1",
            "region": "r-2",
            "value": "12",
            "unit": "",
            "component": "",
            "notes": "",
            "locator": f"{scan_src} | page 1 | r-2",
        }
    )
    _write_json(gold_file, gold)

    scores = kcs_eval.score(run_dir)
    assert scores["groups"]["scan"]["n_gold"] == 1
    assert scores["groups"]["scan"]["coverage"] == "0"  # 0 readings of 1 gold field
    assert scores["groups"]["scan"]["exactness"] is None
    assert scores["status"] == "cannot_score"


# ---------------------------------------------------------------------------
# 13-13: the remaining CR-01 — designate gold with a BLANK page, and the real
# propose_grid cell locator that records no source (EVAL-02, D-13, D-02, D-01)
# ---------------------------------------------------------------------------


def _designate_blank_page_run(tmp_path, group="vector") -> Path:
    """The remaining-CR-01 fixture: the DESIGNATE-seeded gold shape, whose page is
    BLANK because `_seed_region` never opened the document, beside the real
    `{sha[:8]}-p{page}-{n}` proposal an extract writes — which does carry page 1.

    Deliberately NOT `_real_id_score_run`: that helper plants gold `page: 1`, the
    identity coincidence that hid this hole from the 13-08 suite (WR-06).
    """
    from kcs_core.run import sha256_file

    run_dir = _locked_catalog_run(tmp_path)
    src = _recorded_source(run_dir)
    catalog_file = run_dir / "eval" / "catalog.json"
    stored = json.loads(catalog_file.read_text(encoding="utf-8"))
    stored["sources"] = [
        {
            "path": str(src),
            "sha256": sha256_file(src),
            "file_type": "PDF",
            "group": group,
            "role": "holdout",
        }
    ]
    stored["regions"] = [
        {
            "region_id": "r-1",
            "source": str(src),
            "page": None,  # _seed_region leaves the page blank, by design
            "group": group,
            "fields": [
                {
                    "field_id": "f-1",
                    "source": str(src),
                    "page": None,
                    "region": "r-1",
                    "group": group,
                    "scored": True,
                }
            ],
        }
    ]
    _write_json(catalog_file, stored)
    _write_json(
        run_dir / "eval" / "gold.json",
        {
            "fields": [
                {
                    "field_id": "f-1",
                    "source": str(src),
                    "page": "",  # JSON null / empty — never the string "1"
                    "region": "r-1",
                    "value": LABEL_C30,
                    "unit": "",
                    "component": "",
                    "notes": "",
                    "locator": f"{src} | r-1",
                }
            ]
        },
    )
    locator = {
        "source": str(src),
        "page": 1,
        "space": "unrotated_mediabox",
        "bbox": ["0", "0", "10", "10"],
    }
    _write_json(
        run_dir / "culvert" / "proposals" / f"{REAL_EXTRACTOR_ID}.json",
        {
            "evidence_id": REAL_EXTRACTOR_ID,
            "raw": LABEL_C30,
            "value": None,
            "locator": dict(locator),
            "status": "proposed",
            "extractor_original": {
                "raw": LABEL_C30,
                "value": None,
                "locator": dict(locator),
            },
        },
    )
    return run_dir


def test_score_matches_designate_blank_gold_page(tmp_path):
    """EVAL-02 / CR-01 / D-13 / D-02: designate-style gold `f-1` — answered C30
    from the source, page left BLANK by `_seed_region` — matches the real
    `{sha[:8]}-p1-1` proposal on that same hold-out source. The reading is
    recorded against `f-1` and covers it, instead of being a pile of unmatched
    extras with exactness 0."""
    from kcs_core import eval as kcs_eval

    run_dir = _designate_blank_page_run(tmp_path)
    scores = kcs_eval.score(run_dir)
    group = scores["groups"]["vector"]
    records = group["records"]
    assert [record["evidence_id"] for record in records] == [REAL_EXTRACTOR_ID]
    assert [record["field_id"] for record in records] == ["f-1"]
    assert "extra_proposal" not in {row["error_class"] for row in scores["errors"]}
    assert scores["errors"] == []
    assert group["exactness"] == "1"
    assert group["coverage"] == "1"
    assert group["status"] == "measured_pass"


def test_score_grid_cell_without_source_is_not_holdout(tmp_path):
    """EVAL-02 / D-01 / CR-01: the REAL `culvert.propose_grid` cell locator is
    `{space, page, bbox}` with the source on the GRID record, so a cell whose grid
    names an outsider path — the KM122 development corpus, never a designated
    hold-out — must neither enter a group's records nor become an error row. A
    field proposal that STILL records no source (no grid parent to inherit from)
    is omitted too: an unattributable reading is not a hold-out extra. The vector
    C30 pair is untouched."""
    from kcs_core import eval as kcs_eval

    run_dir = _designate_blank_page_run(tmp_path)
    outsider = tmp_path / "KM122-development.pdf"
    outsider.write_bytes(b"%PDF-1.4 KM122 development corpus (never the hold-out)\n")
    cell = {
        "id": "c0",
        "row": 0,
        "col": 0,
        "raw": "99",
        "value": "99",
        # culvert.py: the cell locator records space/page/bbox ONLY, no source
        "locator": {
            "space": "unrotated_mediabox",
            "page": 1,
            "bbox": ["0", "0", "5", "5"],
        },
        "status": "ok",
    }
    _write_json(
        run_dir / "culvert" / "grids" / "g-km122.json",
        {
            "grid_id": "g-km122",
            "region_id": "g-km122",
            "source": str(outsider),  # develop-style outsider: role is not holdout
            "page": 1,
            "space": "unrotated_mediabox",
            "status": "proposed",
            "cells": [cell],
            "extractor_original": {"cells": [dict(cell)], "title_row": [], "unit_row": []},
        },
    )
    _write_json(
        run_dir / "culvert" / "proposals" / "beefcafe-p1-1.json",
        {
            "evidence_id": "beefcafe-p1-1",
            "raw": "7",
            "value": "7",
            "status": "proposed",
            "extractor_original": {"raw": "7", "value": "7"},
        },
    )

    scores = kcs_eval.score(run_dir)
    vector = scores["groups"]["vector"]
    assert [record["evidence_id"] for record in vector["records"]] == [REAL_EXTRACTOR_ID]
    assert [record["field_id"] for record in vector["records"]] == ["f-1"]
    assert scores["groups"]["scan"]["records"] == []
    assert scores["errors"] == []
    assert vector["exactness"] == "1"
    assert vector["coverage"] == "1"
    assert scores["status"] == "measured_pass"
