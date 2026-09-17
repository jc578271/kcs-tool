"""Wave 0 audit-pack tests (AUD-01, D-01..D-04, D-13..D-16).

The modules under test (kcs_core.audit) are created in 06-02/06-03; imports
live inside the test functions so collection succeeds and the tests fail at
runtime until those plans land. No production code is implemented here.
"""

import json
from decimal import Decimal
from pathlib import Path

from kcs_core.calc import compute_aea
from kcs_core.result import write_tabular, write_volume
from kcs_core.station import Station
from kcs_core.tabular import SeriesMapping, TabularMapping, TableRow, TabularTable

GOLDEN = Path(__file__).parent / "golden"
K95_FIXTURE = GOLDEN / "k95_km30620_km30800.json"
K98_FIXTURE = GOLDEN / "k98_km30087_km30220.json"


def _load(name):
    return json.loads((GOLDEN / name).read_text(encoding="utf-8"))


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _table_from_fixture(fixture):
    series = fixture["series"]
    rows = [
        TableRow(
            Station(entry["metres"], Decimal(entry["metres"]), entry["metres"]),
            {series: Decimal(entry["area"])},
            {},
        )
        for entry in fixture["stations"]
    ]
    mapping = TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping(series, series)]
    )
    return TabularTable(mapping=mapping, rows=rows)


def _combined_table():
    """One TabularTable covering both fixture ranges (K95 + K98 stations)."""
    rows = []
    seen = set()
    for name in (K95_FIXTURE.name, K98_FIXTURE.name):
        for entry in _load(name)["stations"]:
            metres = entry["metres"]
            if metres in seen:
                continue
            seen.add(metres)
            rows.append(
                TableRow(
                    Station(metres, Decimal(metres), metres),
                    {"design": Decimal(entry["area"])},
                    {},
                )
            )
    mapping = TabularMapping(
        sheet=None, station_col="station", areas=[SeriesMapping("design", "design")]
    )
    return TabularTable(mapping=mapping, rows=rows)


def _source_record():
    """Identity-only source record: path, size, sha256 — never bytes (D-01)."""
    return {
        "path": "templates/13 Nghiem thu dot 13/K95.xlsm",
        "size": 12345,
        "sha256": "a" * 64,
        "file_type": "xlsm",
        "role": "template",
    }


def _run_dir(tmp_path, paused=False):
    """Minimal run dir: identity records, combined tabular, mapping snapshot."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    _write_json(run_dir / "run.json", {"status": "active", "sources": [_source_record()]})
    _write_json(run_dir / "profile_snapshot.json", {"mapping_version": "v2"})
    if paused:
        _write_json(run_dir / "areas.json", {"run_status": "paused"})
    write_tabular(run_dir, _combined_table())
    return run_dir


def test_draft_while_unresolved(tmp_path):
    """A paused run yields audit-DRAFT.json, never audit.json, and the draft
    checkpoints list what is missing rather than an accepted pack (D-03)."""
    from kcs_core.audit import build_audit

    run_dir = _run_dir(tmp_path, paused=True)
    audit = build_audit(run_dir)
    assert (run_dir / "audit-DRAFT.json").is_file()
    assert not (run_dir / "audit.json").exists()
    assert audit["kind"] == "draft"
    assert audit["checkpoints"]


def test_accepted_refuses_overwrite(tmp_path):
    """When all gates pass, the first write creates immutable audit.json and a
    second write raises AuditError naming the existing file (D-03)."""
    import pytest

    from kcs_core.audit import AuditError, write_audit
    from kcs_core.golden_gate import verify_golden

    run_dir = _run_dir(tmp_path)
    verify_golden(run_dir)  # fresh both-fixture pass on the committed table
    first = write_audit(run_dir)
    assert first.name == "audit.json"
    accepted = json.loads(first.read_text(encoding="utf-8"))
    assert accepted["kind"] == "accepted"
    with pytest.raises(AuditError) as ei:
        write_audit(run_dir)
    assert "already exists" in " ".join(ei.value.errors)


def test_embeds_source_hashes_and_mapping_version(tmp_path):
    """Audit JSON carries source path/size/sha256 and the mapping version; no
    source file bytes are embedded (D-01)."""
    from kcs_core.audit import build_audit

    run_dir = _run_dir(tmp_path)
    audit = build_audit(run_dir)
    assert audit["sources"]
    for src in audit["sources"]:
        assert {"path", "size", "sha256"} <= set(src)
    assert audit["mapping"]["version"] == "v2"
    text = json.dumps(audit)
    assert "vbaProject" not in text  # no embedded source payload


def test_effective_geometry_chain(tmp_path):
    """Only the selected (role-assigned) entity ids and their ordered
    coordinates appear; unused discovered entities are omitted (D-02)."""
    from kcs_core.audit import build_audit

    run_dir = _run_dir(tmp_path)
    summaries = run_dir / "summaries"
    summaries.mkdir()
    _write_json(
        summaries / "sec-30620.json",
        {
            "section_id": "sec-30620",
            "roles": {"existing": ["A1"], "design": ["B2"], "as-built": [], "k-boundary": []},
            "closures": [],
            "entities": {
                "A1": {
                    "handle": "A1",
                    "dxftype": "LWPOLYLINE",
                    "points": [{"x": "0", "y": "0"}, {"x": "10", "y": "0"}],
                },
                "B2": {
                    "handle": "B2",
                    "dxftype": "LWPOLYLINE",
                    "points": [{"x": "0", "y": "2"}, {"x": "10", "y": "2"}],
                },
                "ZZ": {  # discovered but never selected into a role
                    "handle": "ZZ",
                    "dxftype": "LINE",
                    "points": [{"x": "99", "y": "99"}, {"x": "100", "y": "100"}],
                },
            },
        },
    )
    audit = build_audit(run_dir)
    section = next(s for s in audit["geometry"] if s["section_id"] == "sec-30620")
    handles = [e["handle"] for e in section["entities"]]
    assert handles == ["A1", "B2"]  # roles order; ZZ omitted
    assert section["entities"][0]["points"] == [{"x": "0", "y": "0"}, {"x": "10", "y": "0"}]


def test_aea_step_trace(tmp_path):
    """Every AEA interval keeps L, A1, A2, full-precision V, the formula,
    profile_version, policy and its displayed value (D-04)."""
    from kcs_core.audit import build_audit
    from kcs_core.golden import GoldenProfile

    run_dir = _run_dir(tmp_path)
    fixture = _load(K95_FIXTURE.name)
    result = compute_aea(_table_from_fixture(fixture), fixture["range_start"], fixture["range_end"])
    write_volume(run_dir, result)
    audit = build_audit(run_dir)
    steps = audit["quantities"]["aea"]
    assert len(steps) == len(result.intervals["design"])
    for step in steps:
        for key in ("L", "A1", "A2", "V", "formula", "profile_version", "displayed", "policy"):
            assert key in step
        v = Decimal(step["V"])
        assert v == Decimal(step["L"]) * (Decimal(step["A1"]) + Decimal(step["A2"])) / 2
        assert str(GoldenProfile().round_report(v)) == step["displayed"]
        assert "ROUND_HALF_UP" in step["policy"]
        assert "(A1 + A2) / 2" in step["formula"]
        assert step["profile_version"] == "v1"


def test_workbook_step_identities(tmp_path):
    """When dossier/cell_diff.json exists the audit workbook steps copy the
    first sheet/ref and every diffs[] sheet/ref plus the remaining core/excel
    values; a missing sidecar invents no cells (D-04)."""
    from kcs_core.audit import build_audit

    run_dir = _run_dir(tmp_path)
    audit = build_audit(run_dir)
    assert audit["quantities"]["workbook"] == []

    diffs = [
        {"sheet": "KL", "ref": "F13", "core": "734.55", "excel": "734.55"},
        {"sheet": "dtich", "ref": "G60", "core": "12907.6", "excel": "12907.60"},
        {"sheet": "dtich", "ref": "G77", "core": "73484.23815", "excel": "73484.23815000006"},
    ]
    _write_json(
        run_dir / "dossier" / "cell_diff.json",
        {"first": {"sheet": "KL", "ref": "F13"}, "diffs": diffs},
    )
    audit = build_audit(run_dir)
    steps = audit["quantities"]["workbook"]
    assert [(s["sheet"], s["ref"]) for s in steps] == [
        ("KL", "F13"),
        ("dtich", "G60"),
        ("dtich", "G77"),
    ]
    assert steps[1]["core"] == "12907.6"
    assert steps[2]["excel"] == "73484.23815000006"


def test_lift_step_identities(tmp_path):
    """When previews/*.json exist, audit lift steps retain section_id,
    lift_index, side and component_id (D-04)."""
    from kcs_core.audit import build_audit

    run_dir = _run_dir(tmp_path)
    _write_json(
        run_dir / "previews" / "sec-30620.json",
        {
            "section_id": "sec-30620",
            "lifts": [
                {"lift_index": 1, "side": "left", "component_id": "left-1"},
                {"lift_index": 1, "side": "right", "component_id": "right-1"},
            ],
        },
    )
    audit = build_audit(run_dir)
    steps = audit["quantities"]["lift"]
    assert [(s["section_id"], s["lift_index"], s["side"], s["component_id"]) for s in steps] == [
        ("sec-30620", 1, "left", "left-1"),
        ("sec-30620", 1, "right", "right-1"),
    ]


def test_approval_classification():
    """Every ledger row is effective, superseded, rejected or stale with a
    reason; stale/superseded keep the approved hash plus the replacing/current
    hash (D-13, D-15)."""
    from kcs_core.audit import classify_decisions

    ledgers = {
        "approvals": [
            {
                "gate": "areas",
                "action": "confirm",
                "section_id": "sec-1",
                "summary_hash": "h1",
                "approved": True,
            },
            {
                "gate": "areas",
                "action": "confirm",
                "section_id": "sec-1",
                "summary_hash": "h2",
                "approved": True,
            },
        ],
        "remaining_approvals": [
            {"gate": "remaining", "action": "approve", "summary_hash": "h7", "approved": True},
        ],
        "lift_approvals": [],
        "dossier_approvals": [
            {
                "gate": "dossier",
                "action": "approve_manifest",
                "summary_hash": "h3",
                "approved": False,
            },
        ],
    }
    current_hashes = {
        "areas:confirm:sec-1": "h2",
        "remaining:approve": "h9",
        "dossier:approve_manifest": "h3",
    }
    rows = classify_decisions(ledgers, current_hashes)
    assert len(rows) == 4
    assert all(r["decision"] in ("effective", "superseded", "rejected", "stale") for r in rows)
    assert all(r.get("reason") for r in rows)
    areas_rows = [r for r in rows if r["gate"] == "areas"]
    assert [r["decision"] for r in areas_rows] == ["superseded", "effective"]
    # superseded keeps the approved hash and the replacing hash (D-15)
    assert areas_rows[0]["summary_hash"] == "h1"
    assert areas_rows[0]["replacing_hash"] == "h2"
    # stale keeps the approved hash and the current hash (D-15)
    stale = next(r for r in rows if r["decision"] == "stale")
    assert stale["summary_hash"] == "h7"
    assert stale["current_hash"] == "h9"
    rejected = next(r for r in rows if r["decision"] == "rejected")
    assert rejected["approved"] is False


def test_legacy_provenance_uninvented():
    """A legacy row missing timestamp/driver gets provenance legacy with a
    missing list; no field is ever invented (D-14, D-16)."""
    from kcs_core.audit import classify_decisions

    ledgers = {
        "approvals": [
            {
                "section_id": "sec-1",
                "summary_hash": "h1",
                "approved": True,
                "reviewer": "Nguyen Van A",
            },
            {"section_id": "sec-2", "summary_hash": "h2", "approved": True},
        ],
        "remaining_approvals": [],
        "lift_approvals": [],
        "dossier_approvals": [],
    }
    current_hashes = {"areas:confirm:sec-1": "h1", "areas:confirm:sec-2": "h2"}
    rows = classify_decisions(ledgers, current_hashes)
    for row in rows:
        assert row["provenance"] == "legacy"
        for field in ("timestamp", "driver", "core_version", "gate", "action"):
            assert field in row["missing"]
    # reviewer kept when present, never invented when absent
    with_reviewer = next(r for r in rows if r.get("reviewer") == "Nguyen Van A")
    assert "reviewer" not in with_reviewer["missing"]
    without_reviewer = next(r for r in rows if r.get("section_id") == "sec-2")
    assert "reviewer" in without_reviewer["missing"]
    assert without_reviewer.get("reviewer") is None


def test_real_tokens_classify_effective(tmp_path):
    """Real D-14 tokens — a lift range token (gate/action range/range), a
    dossier manifest token (gate=action print_manifest) and a remaining overrun
    token (gate=overrun) — match _current_hashes and classify effective (D-15).

    Regression for CR-01: the decision key must ride the ledger's vocabulary
    (lift:range / dossier:print_manifest / remaining:approve), never the
    verbatim gate:action the token happens to carry."""
    from kcs_core.audit import LEDGERS, _current_hashes, classify_decisions
    from kcs_core.dossier import manifest_token, write_dossier_approvals
    from kcs_core.lift import range_approval_token
    from kcs_core.profile import summary_hash
    from kcs_core.result import write_lift_approvals, write_remaining_approvals

    run_dir = _run_dir(tmp_path)
    _write_json(
        run_dir / "sections.json",
        {"sections": [{"section_id": "sec-30620"}]},
    )
    _write_json(run_dir / "previews" / "sec-30620.json", {"section_id": "sec-30620"})

    write_lift_approvals(run_dir, range_approval_token(run_dir, "30620-30800"))

    manifest = {"order": ["BIA1", "DM"], "sheets": [{"sheet": "BIA1"}]}
    _write_json(run_dir / "dossier" / "print_manifest.json", manifest)
    write_dossier_approvals(run_dir, manifest_token(manifest))

    rows_payload = [{"station": {"metres": "30620"}, "remaining_after_current": "0"}]
    payload_hash = summary_hash({"rows": rows_payload})
    _write_json(
        run_dir / "remaining.json",
        {"rows": rows_payload, "remaining_payload_hash": payload_hash},
    )
    write_remaining_approvals(
        run_dir, {"gate": "overrun", "approved": True, "summary_hash": payload_hash}
    )

    ledgers = {
        name: json.loads((run_dir / f"{name}.json").read_text(encoding="utf-8"))
        if (run_dir / f"{name}.json").exists()
        else []
        for name in LEDGERS
    }
    rows = classify_decisions(ledgers, _current_hashes(run_dir))
    by_gate = {r["gate"]: r["decision"] for r in rows}
    assert by_gate["range"] == "effective"  # lift range token
    assert by_gate["print_manifest"] == "effective"  # manifest token
    assert by_gate["overrun"] == "effective"  # overrun token


def test_pdf_calibration_in_geometry_chain(tmp_path):
    """After a 07-02-style confirmed PDF summary exists, the audit geometry
    section for that section_id projects the summary's PDF evidence — source,
    page, region, calibration anchors, s_h/s_v, tim/datum, calibration_hash,
    transform and raster_draft — instead of dropping it at projection time;
    unselected discovered paths stay omitted (ING-05, D-02, D-05, D-13)."""
    from kcs_core.audit import build_audit
    from kcs_core.run import start_run
    from tests.test_pdf_volume import _confirm_pdf_section, _synthetic_pdf

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    sid, _summary = _confirm_pdf_section(run_dir, src, 0)
    # D-10: a registered raster draft lands on the summary as provenance
    from kcs_core import pdfimg

    pdfimg.register_raster_draft(
        run_dir,
        sid,
        [{"line_id": "draft-0", "points": [[100, 500], [200, 500]], "confidence": "high"}],
        "Antigravity",
    )

    audit = build_audit(run_dir)
    section = next(s for s in audit["geometry"] if s["section_id"] == sid)
    for key in (
        "source",
        "page",
        "region",
        "calibration",
        "calibration_hash",
        "transform",
        "raster_draft",
    ):
        assert key in section, f"audit geometry dropped {key}"
    assert section["source"] == str(src)
    assert section["page"] == 0
    cal = section["calibration"]
    for anchor_key in ("h_anchors", "v_anchors", "s_h", "s_v", "tim", "datum", "datum_elev"):
        assert anchor_key in cal, f"calibration evidence lost: {anchor_key}"
    assert str(Decimal(cal["s_h"])) == cal["s_h"]  # Decimal string, never float (D-05)
    assert section["calibration_hash"]
    assert section["transform"]["y_flip"] is True
    assert section["raster_draft"]["trusted"] is False
    assert section["raster_draft"]["proposer"] == "Antigravity"
    # unselected discovered paths stay omitted: only the four picked lines
    picked = sorted(section["roles"]["existing"] + section["roles"]["design"] + section["closures"])
    assert [e["handle"] for e in section["entities"]] == picked


def test_pdf_decision_keys():
    """A pdf_calibration row keys as pdf:calibration:{sid} and a pdf_geometry
    row as pdf:geometry:{sid}; CAD confirm rows without those gates still key
    as areas:confirm:{sid}; a superseded geometry row keeps its approved hash
    plus the replacing hash (D-14, D-15)."""
    from kcs_core.audit import _decision_key, classify_decisions

    sid = "pdf-p0-30620"
    assert _decision_key("approvals", {"gate": "pdf_calibration", "section_id": sid}) == (
        f"pdf:calibration:{sid}"
    )
    assert _decision_key("approvals", {"gate": "pdf_geometry", "section_id": sid}) == (
        f"pdf:geometry:{sid}"
    )
    assert (
        _decision_key("approvals", {"gate": "areas", "action": "confirm", "section_id": "sec-1"})
        == "areas:confirm:sec-1"
    )

    ledgers = {
        "approvals": [
            {
                "gate": "pdf_calibration",
                "section_id": sid,
                "summary_hash": "c1",
                "approved": True,
            },
            # a line edit produced a second geometry approval (D-11/D-14)
            {"gate": "pdf_geometry", "section_id": sid, "summary_hash": "g1", "approved": True},
            {"gate": "pdf_geometry", "section_id": sid, "summary_hash": "g2", "approved": True},
            {
                "gate": "areas",
                "action": "confirm",
                "section_id": "sec-1",
                "summary_hash": "h1",
                "approved": True,
            },
        ],
        "remaining_approvals": [],
        "lift_approvals": [],
        "dossier_approvals": [],
    }
    current_hashes = {
        f"pdf:calibration:{sid}": "c1",
        f"pdf:geometry:{sid}": "g2",
        "areas:confirm:sec-1": "h1",
    }
    rows = classify_decisions(ledgers, current_hashes)
    pdf_cal = next(r for r in rows if r["gate"] == "pdf_calibration")
    assert pdf_cal["decision"] == "effective"
    geom = [r for r in rows if r["gate"] == "pdf_geometry"]
    assert [r["decision"] for r in geom] == ["superseded", "effective"]
    # the stale (post-edit) row keeps the approved hash plus the replacing hash
    assert geom[0]["summary_hash"] == "g1"
    assert geom[0]["replacing_hash"] == "g2"
    cad = next(r for r in rows if r["gate"] == "areas")
    assert cad["decision"] == "effective"


def test_pdf_token_provenance_current():
    """WR-01: a fresh PDF token carries the D-14 provenance fields at ROW level
    (the lift/dossier splat shape), so classify_decisions marks it current with
    no missing list — the nested official_provenance shape that classified every
    PDF approval legacy is gone. PROVENANCE_FIELDS and the classifier are
    unchanged."""
    from kcs_core.audit import classify_decisions
    from kcs_core.pdfimg import geometry_token
    from kcs_core.profile import summary_hash

    sid = "pdf-p0-30620"
    payload = {"section_id": sid, "calibration": {"s_h": "0.1"}, "units_confirmed": True}
    token = geometry_token(sid, payload, reviewer="Nguyen Van A", driver="mcp")
    rows = classify_decisions(
        {
            "approvals": [token],
            "remaining_approvals": [],
            "lift_approvals": [],
            "dossier_approvals": [],
        },
        {f"pdf:geometry:{sid}": summary_hash(payload)},
    )
    row = next(r for r in rows if r["gate"] == "pdf_geometry")
    assert row["provenance"] == "current"
    assert "missing" not in row
    assert row["decision"] == "effective"
    assert row["reviewer"] == "Nguyen Van A"
    assert row["driver"] == "mcp"


def test_aud03_culvert_domain_skips_golden(tmp_path):
    """AUD-03: a culvert-only run is audited against the culvert accepted
    conditions — the earthwork both-fixture golden row is not appended, the
    payload records which domain produced the pack, and a run that carries
    tabular data still demands the golden pass (add-alongside, D-13)."""
    from kcs_core.audit import build_audit

    run_dir = tmp_path / "culvert"
    run_dir.mkdir()
    _write_json(run_dir / "run.json", {"status": "active", "sources": []})
    (run_dir / "culvert").mkdir()
    _write_json(
        run_dir / "culvert" / "takeoff" / "results.json",
        {"status": "ok", "lines": [], "note": "synthetic"},
    )
    audit = build_audit(run_dir)
    assert audit["domain"] == "culvert"
    assert not any("golden" in reason for reason in audit["checkpoints"])
    assert any("reference set" in reason for reason in audit["checkpoints"])

    earthwork = tmp_path / "earthwork"
    earthwork.mkdir()
    _write_json(earthwork / "run.json", {"status": "active", "sources": []})
    _write_json(earthwork / "tabular.json", {"rows": []})
    audit_ew = build_audit(earthwork)
    assert audit_ew["domain"] == "earthwork"
    assert any("golden" in reason for reason in audit_ew["checkpoints"])


def test_pdf_only_run_stays_draft(tmp_path):
    """A run with confirmed PDF areas but no tabular.json writes
    audit-DRAFT.json and never audit.json; verify_golden still fails closed on
    the missing tabular data (ING-05, RESEARCH open question 2)."""
    import pytest

    from kcs_core.audit import build_audit
    from kcs_core.golden_gate import GoldenGateError, verify_golden
    from kcs_core.result import write_areas
    from kcs_core.run import start_run
    from tests.test_pdf_volume import _confirm_pdf_section, _synthetic_pdf

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    _confirm_pdf_section(run_dir, src, 0)
    from kcs_core.area import compute_areas

    write_areas(run_dir, compute_areas(run_dir))

    audit = build_audit(run_dir)
    assert (run_dir / "audit-DRAFT.json").is_file()
    assert not (run_dir / "audit.json").exists()
    assert audit["kind"] == "draft"
    assert any("golden" in c for c in audit["checkpoints"])
    with pytest.raises(GoldenGateError):
        verify_golden(run_dir)


def test_pdf_host_sequence_documents_work_copy():
    """HOST_SEQUENCE documents the D-16 work-copy host contract: a non-empty
    tuple of strings that plots/PDF-exports into a run/work path and never
    instructs saving over the recorded source DWG (D-16, T-07-03). The D-16
    paired exercise on the sample DWG is a human UAT item — no fixture
    measurements are invented here."""
    from kcs_core.pdfimg import HOST_SEQUENCE

    assert isinstance(HOST_SEQUENCE, tuple)
    assert HOST_SEQUENCE
    assert all(isinstance(s, str) and s.strip() for s in HOST_SEQUENCE)
    text = " ".join(HOST_SEQUENCE).lower()
    assert "pdf" in text or "plot" in text  # a plot/PDF export is documented
    assert "work" in text or "run" in text  # into a run/work path
    # the recorded source is never saved: no drawing/save instruction on it
    assert "drawing/save" not in text
    assert "qsave" not in text
    assert "read-only" in text  # the source open step states read-only


def test_aud03_culvert_accepted(tmp_path):
    """AUD-03 / D-14: a culvert-only run whose whole set was released is audited
    against the culvert conditions and reaches kind accepted WITHOUT the earthwork
    both-fixture golden row — the K95/K98 fixtures are simply not demanded of a
    run that carries none of their data (add-alongside, never a check deletion)."""
    from kcs_core.audit import build_audit
    from kcs_core.culvert_output import promote_set
    from tests.test_culvert_output import _releasable_run

    run_dir = _releasable_run(tmp_path)
    promote_set(run_dir, "export-A", "Tran Thi Lan", "cli")
    audit = build_audit(run_dir)

    assert audit["domain"] == "culvert"
    assert audit["checkpoints"] == []
    assert audit["kind"] == "accepted"
    assert not any("golden" in reason for reason in audit["checkpoints"])
    assert (run_dir / "audit.json").is_file()


def test_aud03_culvert_trace(tmp_path):
    """AUD-03: every culvert number is traceable. Each rows.json row appears in
    quantities.culvert with its component, locator, source sha256, formula, the
    operands it names, the conversion and rounding rule ids that ground it and the
    group decision id — and where one of those is genuinely absent the trace names
    it in `pending` instead of leaving a hole."""
    from kcs_core.audit import audit_payload

    from tests.test_culvert_output import _releasable_run

    run_dir = _releasable_run(tmp_path)
    rows = json.loads(
        (run_dir / "culvert" / "reconcile" / "rows.json").read_text(encoding="utf-8")
    )["rows"]
    traces = audit_payload(run_dir)["quantities"]["culvert"]

    assert [trace["row_id"] for trace in traces] == [row["row_id"] for row in rows]
    for trace in traces:
        assert trace["component"] and trace["unit"] and trace["status"]
        assert trace["locator"] or "locator" in trace["pending"]
        assert trace["source_sha256"] or "source_sha256" in trace["pending"]
        assert trace["operands"] or "operands" in trace["pending"]
        assert trace["conversion_rule_ids"] or "conversion_rule_ids" in trace["pending"]
        assert trace["rounding_rule_ids"] or "rounding_rule_ids" in trace["pending"]
        assert trace["decision_id"] or "decision_id" in trace["pending"]
        assert trace["adjustment_decision_id"] is None  # no adjustment was recorded
    # The fixtures approve every rule kind, so the ids are real, not pending.
    assert all(trace["conversion_rule_ids"] for trace in traces)
    assert all(trace["rounding_rule_ids"] for trace in traces)


def test_aud03_culvert_payload(tmp_path):
    """AUD-03 / DOC-07: outputs.culvert_export names the released export id and
    the SIX files of the accepted set with their live sha256 — the audit points at
    the promoted artefacts, it never re-states them from memory."""
    from kcs_core.audit import audit_payload
    from kcs_core.culvert_output import promote_set
    from kcs_core.run import sha256_file

    from tests.test_culvert_output import _releasable_run

    run_dir = _releasable_run(tmp_path)
    promoted = promote_set(run_dir, "export-A", "Tran Thi Lan", "cli")
    export = audit_payload(run_dir)["outputs"]["culvert_export"]
    accepted = run_dir / "culvert" / "output" / "export-A"
    names = {
        "quantity.xlsx",
        "quantity.pdf",
        "purchase.xlsx",
        "purchase.pdf",
        "audit.json",
        "export.json",
    }

    assert export["export_id"] == "export-A"
    assert export["set"] == accepted.name
    assert {entry["path"] for entry in export["files"]} == names
    assert {path.name for path in promoted} == names
    for entry in export["files"]:
        assert entry["sha256"] == sha256_file(accepted / entry["path"])
        assert entry["sha256"]  # never an empty hash
