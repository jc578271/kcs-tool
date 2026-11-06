"""Wave 0 ops-envelope tests (RUN-01, D-06, D-10, D-11).

kcs_core.ops is created in 06-02/06-04; its imports live inside the test
functions so collection succeeds and the tests fail at runtime until those
plans land. CLI subcommands verify/audit land in 06-02, lift/dossier/repair
ops in 06-04.
"""

import io
import json
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from kcs_cli import main as cli_main

GOLDEN = Path(__file__).parent / "golden"

TRANSPORT_KEYS = {"driver", "timestamp", "created_at", "generated_at", "at"}


def _write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _combined_csv(tmp_path):
    """One CSV covering both fixture ranges so the run's golden gate can pass
    on both committed fixtures."""
    rows = ["station,design"]
    seen = set()
    for name in ("k95_km30620_km30800.json", "k98_km30087_km30220.json"):
        fixture = json.loads((GOLDEN / name).read_text(encoding="utf-8"))
        for entry in fixture["stations"]:
            metres = entry["metres"]
            if metres in seen:
                continue
            seen.add(metres)
            rows.append(f"{metres},{entry['area']}")
    path = tmp_path / "combined.csv"
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def _fixture_run(tmp_path, monkeypatch):
    """A started + ingested run (CLI in-process) over the combined CSV."""
    src = tmp_path / "combined.csv"
    src.write_bytes(_combined_csv(tmp_path).read_bytes())
    monkeypatch.chdir(tmp_path)
    assert cli_main.main(["--workspace", str(tmp_path), "start", "--source", str(src)]) == 0
    run_dir = next((tmp_path / "runs").iterdir())
    assert (
        cli_main.main(
            [
                "--workspace",
                str(tmp_path),
                "ingest",
                "--run",
                run_dir.name,
                "--source",
                str(src),
                "--station-col",
                "station",
                "--area",
                "design=design",
            ]
        )
        == 0
    )
    return run_dir


def _tracer_summary(model, section_id="sec-30620"):
    """Mirror conftest.build_tracer_summary (importlib mode cannot import it)."""
    by_layer = {}
    for e in model.entities:
        by_layer.setdefault(e.layer, []).append(e)
    existing = by_layer["HT"][0]
    design = by_layer["TK"][0]
    closures = by_layer["CLOSE"]
    return {
        "section_id": section_id,
        "station": {
            "original": "Km30+620",
            "metres": "30620",
            "canonical_id": "30620",
        },
        "roles": {
            "existing": [existing.handle],
            "design": [design.handle],
            "as-built": [],
            "k-boundary": [],
        },
        "closures": [c.handle for c in closures],
        "not_applicable": {
            "as-built": "no as-built line in section",
            "k-boundary": "no K boundary in section",
        },
        "units": "metres",
        "units_confirmed": True,
        "lobes": [],
        "repairs": [],
        "assignment": {},
        "blocked": False,
        "entities": {
            e.handle: {
                "dxftype": e.dxftype,
                "layer": e.layer,
                "aci": e.aci,
                "linetype": e.linetype,
                "closed": e.closed,
                "points": [
                    {"x": str(p.x), "y": str(p.y), "bulge": str(p.bulge)}
                    for p in e.points
                ],
                "text": e.text,
                "insert": [str(e.insert[0]), str(e.insert[1])] if e.insert else None,
            }
            for e in model.entities
        },
    }


def _proposal_run(tmp_path, monkeypatch):
    """A run ready for all three proposal ops: one confirmed tracer section
    (lift preview derivation), the tracer DXF + discovered sections + profile
    (repair propose), and a staged xlsm + fake template (dossier manifest)."""
    from kcs_core.cad import parse_dxf
    from kcs_core.geometry import Region, discover
    from kcs_core.ops import _default_profile
    from kcs_core.profile import confirm_section
    from kcs_core.result import write_profile, write_sections
    from kcs_core.run import start_run

    fixture = Path(__file__).parent / "fixtures"
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes((fixture / "dummy_source.dwg").read_bytes())
    run_dir = start_run(tmp_path, [src])

    work = run_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    dxf = work / "tracer_section.dxf"
    dxf.write_bytes((fixture / "tracer_section.dxf").read_bytes())
    profile = _default_profile()
    write_profile(run_dir, profile)
    model = parse_dxf(dxf)
    region = Region(Decimal("-1"), Decimal("-1"), Decimal("11"), Decimal("4"))
    proposals = discover(run_dir, model, region, profile)
    write_sections(run_dir, proposals)
    confirm_section(run_dir, _tracer_summary(model))

    staging = run_dir / "dossier" / "staging"
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "DIAGNOSTIC.xlsm").write_bytes(b"PK staged")
    template = tmp_path / "04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm"
    template.write_bytes(b"PK template")
    order = ["In HS", "Muc luc", "DATA", "Lytrinh", "dtich", "KL", "PYC", "NT", "KT"]
    layout = [
        {"name": n, "print_area": "A1:E9", "page_count": 1, "paper": 9,
         "orientation": 1, "blank": False}
        for n in order
    ]
    import kcs_core.dossier as d

    monkeypatch.setattr(d.template_map, "print_set_from_macro", lambda t: order)
    monkeypatch.setattr(d.office, "inspect_print_layout", lambda staged, sheets: layout)
    return run_dir, template


def _tamper_tabular(run_dir):
    """Double one K95 station's area so the fresh golden gate fails."""
    path = run_dir / "tabular.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for row in data["rows"]:
        if row["station"]["metres"] == "30700":
            row["areas"]["design"] = str(float(row["areas"]["design"]) * 2)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _capture_main(monkeypatch, argv):
    """Run CLI main with captured UTF-8 stdout/stderr (WR-07 pattern)."""
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    rc = cli_main.main(argv)
    out.flush()
    err.flush()
    return rc, out.buffer.getvalue().decode("utf-8"), err.buffer.getvalue().decode("utf-8")


def _has_triple(env):
    """D-11: summary + canonical_payload + payload_hash on data or a
    checkpoints item."""

    def has(obj):
        return isinstance(obj, dict) and {"summary", "canonical_payload", "payload_hash"} <= set(obj)

    data = env.get("data")
    if has(data):
        return True
    return any(has(c) for c in env.get("checkpoints", []))


def test_envelope_keys(tmp_path, monkeypatch):
    """An ops result carries exactly the five D-10 keys."""
    from kcs_core.ops import op_volume

    run_dir = _fixture_run(tmp_path, monkeypatch)
    env = op_volume(str(run_dir), "Km30+620", "Km30+800")
    assert set(env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    assert env["status"] == "ok"
    assert env["data"]["totals_displayed"]["design"] == "73484.24"


def test_verify_golden_blocked_status(tmp_path, monkeypatch):
    """op_verify_golden returns ok on the matching run and blocked after the
    tabular data diverges from the committed fixtures (D-06, D-10)."""
    from kcs_core.ops import op_verify_golden

    run_dir = _fixture_run(tmp_path, monkeypatch)
    env = op_verify_golden(str(run_dir))
    assert env["status"] == "ok"
    assert set(env) == {"status", "data", "artifacts", "checkpoints", "errors"}

    _tamper_tabular(run_dir)
    env = op_verify_golden(str(run_dir))
    assert env["status"] == "blocked"
    assert env["errors"]
    assert any("golden_report.json" in a for a in env["artifacts"])


def test_cli_verify_first_mismatch_and_count(tmp_path, monkeypatch):
    """kcs verify on a failing run prints the first mismatch, the mismatch
    count and the report path — not the full mismatches list (D-06)."""
    run_dir = _fixture_run(tmp_path, monkeypatch)
    _tamper_tabular(run_dir)
    rc, out, _ = _capture_main(monkeypatch, ["verify", "--run", str(run_dir)])
    assert rc == 2
    assert "golden_report.json" in out
    assert "mismatch" in out.lower()
    # only the first mismatch is rendered: exactly one interval row on stdout
    assert out.lower().count("interval") == 1


def test_cli_audit_draft(tmp_path, monkeypatch):
    """kcs audit on a run with unresolved gates prints the draft path and exits
    0 or 2 per the envelope; no accepted audit.json appears (D-03)."""
    run_dir = _fixture_run(tmp_path, monkeypatch)
    rc, out, _ = _capture_main(monkeypatch, ["audit", "--run", str(run_dir)])
    assert rc in (0, 2)
    assert "audit-DRAFT.json" in out
    assert not (run_dir / "audit.json").exists()


def test_cli_audit_accepted_names_audit_json(tmp_path, monkeypatch):
    """After a passing both-fixture golden verify, op_audit_export accepts and
    the envelope names the written audit.json — never the draft path (CR-02,
    D-03)."""
    from kcs_core.golden_gate import verify_golden
    from kcs_core.ops import op_audit_export

    run_dir = _fixture_run(tmp_path, monkeypatch)
    report = verify_golden(run_dir)
    assert report["passed"], report["mismatches"][:2]
    env = op_audit_export(str(run_dir))
    assert env["status"] == "ok", env.get("errors")
    assert env["artifacts"][0].endswith("audit.json")
    assert (run_dir / "audit.json").is_file()
    assert not (run_dir / "audit-DRAFT.json").exists()


def test_cli_verify_missing_tabular_is_envelope(tmp_path, monkeypatch):
    """kcs verify on a started-but-not-ingested run returns an error envelope
    naming the missing tabular data — never a traceback (CR-03, D-05)."""
    from kcs_core.ops import op_verify_golden

    src = tmp_path / "combined.csv"
    src.write_bytes(_combined_csv(tmp_path).read_bytes())
    monkeypatch.chdir(tmp_path)
    assert cli_main.main(["--workspace", str(tmp_path), "start", "--source", str(src)]) == 0
    run_dir = next((tmp_path / "runs").iterdir())
    env = op_verify_golden(str(run_dir))
    assert env["status"] == "error"
    assert "tabular" in " ".join(env.get("errors", []))


def test_proposal_returns_summary_payload_hash(tmp_path, monkeypatch):
    """op_lift_preview, op_dossier_manifest and op_repair_propose each return
    summary + canonical_payload + payload_hash on data or a checkpoints item;
    fail if any of the three keys is missing from both (D-11)."""
    from kcs_core.ops import op_dossier_manifest, op_lift_preview, op_repair_propose

    run_dir, template = _proposal_run(tmp_path, monkeypatch)
    section_id = "sec-30620"
    envelopes = [
        op_lift_preview(str(run_dir), section_id),
        op_dossier_manifest(str(run_dir), str(template)),
        op_repair_propose(str(run_dir), section_id),
    ]
    for env in envelopes:
        assert env["status"] == "ok"
        assert _has_triple(env)


def test_official_approvals_refuse_missing_or_human_reviewer(tmp_path, monkeypatch):
    """The four approve ops refuse a missing reviewer AND the confirm_section
    hardcoded identity 'human' with status error, before writing anything
    (D-14, GP-4, T-06-11)."""
    from kcs_core.ops import (
        op_dossier_approve_manifest,
        op_dossier_approve_pdf,
        op_lift_approve_range,
        op_lift_approve_section,
    )

    run_dir, _template = _proposal_run(tmp_path, monkeypatch)
    for reviewer in (None, "human"):
        refusals = [
            op_lift_approve_section(str(run_dir), "sec-30620", reviewer=reviewer),
            op_lift_approve_range(str(run_dir), "Km30+620-Km30+800", reviewer=reviewer),
            op_dossier_approve_manifest(str(run_dir), reviewer=reviewer),
            op_dossier_approve_pdf(
                str(run_dir),
                "Km30+620-Km30+800",
                start="Km30+620",
                end="Km30+800",
                template="t.xlsm",
                reviewer=reviewer,
            ),
        ]
        for env in refusals:
            assert env["status"] == "error", reviewer
            assert not (run_dir / "lift_approvals.json").exists()
            assert not (run_dir / "dossier_approvals.json").exists()


def test_proposal_then_approval_split(tmp_path, monkeypatch):
    """op_lift_preview never touches the approval ledger; a separate approve op
    with an explicit reviewer does (D-11, T-06-09)."""
    from kcs_core.ops import op_lift_approve_section, op_lift_preview

    run_dir, _template = _proposal_run(tmp_path, monkeypatch)
    env = op_lift_preview(str(run_dir), "sec-30620")
    assert env["status"] == "ok"
    assert not (run_dir / "lift_approvals.json").exists()

    env = op_lift_approve_section(str(run_dir), "sec-30620", reviewer="QC1")
    assert env["status"] == "ok"
    ledger = json.loads((run_dir / "lift_approvals.json").read_text(encoding="utf-8"))
    assert any(t["section"] == "sec-30620" and t["approved"] for t in ledger)


def test_official_token_provenance(tmp_path, monkeypatch):
    """A new lift approval row persists the D-14 block: timezone-aware
    timestamp, the driver argument, core_version, gate/action, reviewer,
    summary_text and the canonical payload whose hash is summary_hash."""
    from kcs_core.ops import op_lift_approve_range, op_lift_preview
    from kcs_core.profile import summary_hash

    run_dir, _template = _proposal_run(tmp_path, monkeypatch)
    assert op_lift_preview(str(run_dir), "sec-30620")["status"] == "ok"
    env = op_lift_approve_range(
        str(run_dir), "Km30+620-Km30+800", reviewer="QC1", driver="mcp"
    )
    assert env["status"] == "ok"
    ledger = json.loads((run_dir / "lift_approvals.json").read_text(encoding="utf-8"))
    tok = next(t for t in ledger if t["gate"] == "range")
    assert tok["driver"] == "mcp"
    assert tok["reviewer"] == "QC1"
    assert tok["core_version"] == "0.1.0"
    assert tok["action"] == "range"
    assert tok["summary_text"]
    assert datetime.fromisoformat(tok["timestamp"]).tzinfo is not None
    assert tok["canonical_payload"] and tok["summary_hash"] == summary_hash(
        tok["canonical_payload"]
    )
    # MAP-07: every official token honestly records how the decision was made —
    # a caller-typed reviewer is an agent parameter, never a human confirmation.
    assert tok["human_evidence"] == {
        "mechanism": "agent_param",
        "human_confirmed": False,
    }


def test_cli_lift_approve_section_requires_reviewer(tmp_path, monkeypatch):
    """kcs lift --approve-section without --reviewer exits 1 with an error
    envelope (D-14)."""
    run_dir, _template = _proposal_run(tmp_path, monkeypatch)
    rc, _out, err = _capture_main(
        monkeypatch,
        ["lift", "--approve-section", "--run", str(run_dir), "--section", "sec-30620"],
    )
    assert rc == 1
    assert "--reviewer" in err

def test_dossier_select_templates_root_default(tmp_path, monkeypatch):
    """Dossier selection searches only the owning run workspace, never the
    checkout-wide template tree or another job's files."""
    from kcs_core.ops import op_dossier_select

    run_dir = _fixture_run(tmp_path, monkeypatch)
    (run_dir / "remaining.json").write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "station": {
                            "original": original,
                            "metres": metres,
                            "canonical_id": metres,
                        },
                        "status": "ok",
                    }
                    for original, metres in (("Km30+620", "30620"), ("Km30+800", "30800"))
                ]
            }
        ),
        encoding="utf-8",
    )
    env = op_dossier_select(str(run_dir), "Km30+620", "Km30+800", "K95")
    assert env["status"] == "error"
    assert "no exact template matches" in " ".join(env.get("errors", []))


# ---------------------------------------------------------------------------
# 08-03 decision ops (D-04 reject, D-12/D-13 pending, D-02 host probe)
# ---------------------------------------------------------------------------

PDF_RECT = (70, 380, 260, 520)


def _ops_anchors(**overrides):
    """The tracer calibration anchors as the ops anchors JSON argument
    (mirror of test_pdf_calibration._ops_anchors — importlib mode cannot
    import sibling test modules)."""
    data = {
        "h": [[100, 500], [200, 500]],
        "real_distance": "10",
        "v": [[80, 400], [80, 500]],
        "real_delta": "10",
        "tim": [100, 500],
        "datum": [100, 500],
        "datum_elev": "100",
    }
    data.update(overrides)
    return json.dumps(data)


def _synthetic_pdf(path, texts=("Km30+620", "Km30+640")):
    """Two-page vector PDF with known geometry and station words (mirror of
    test_pdf_calibration._synthetic_pdf)."""
    import pymupdf

    doc = pymupdf.open()
    for n in range(2):
        page = doc.new_page(width=842, height=595)
        shape = page.new_shape()
        for a, b in (
            ((100, 500), (200, 500)),
            ((100, 480), (200, 480)),
            ((100, 500), (100, 480)),
            ((200, 500), (200, 480)),
            ((80, 400), (80, 500)),
        ):
            shape.draw_line(pymupdf.Point(*a), pymupdf.Point(*b))
            shape.finish(color=(0, 0, 0), width=1)
            shape.commit()
        page.insert_text((80, 395), texts[n], fontsize=10)
    doc.save(path)
    doc.close()
    return path


def _pdf_calibration_run(tmp_path, anchors=None):
    """A run whose recorded source is the synthetic PDF, with one derived
    calibration proposal via the real op flow."""
    from kcs_core.ops import op_pdf_calibration_propose
    from kcs_core.run import start_run

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    env = op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "30620", PDF_RECT, anchors=anchors or _ops_anchors()
    )
    assert env["status"] == "ok", env.get("errors")
    return run_dir, src


def test_pdf_reject_records_decision(tmp_path):
    """D-04: op_pdf_reject appends a content-hash-bound approvals.json row with
    approved=False + reason and the D-14 provenance block;
    classify_decisions renders it 'rejected' with audit.py untouched; a later
    propose+approve of NEW content still works (append-only ledger); a missing
    reason and the generic 'human' reviewer each return an error envelope."""
    from kcs_core.audit import classify_decisions
    from kcs_core.ops import (
        op_pdf_calibration_approve,
        op_pdf_calibration_propose,
        op_pdf_reject,
    )
    from kcs_core.profile import summary_hash

    run_dir, src = _pdf_calibration_run(tmp_path)
    env = op_pdf_reject(
        str(run_dir), "pdf-p0-30620", "scales do not match the title block", reviewer="QC1"
    )
    assert env["status"] == "ok", env.get("errors")
    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    row = next(r for r in ledger if r.get("gate") == "pdf_calibration")
    assert row["approved"] is False
    assert row["reason"] == "scales do not match the title block"
    assert row["reviewer"] == "QC1"
    assert row["section"] == "pdf-p0-30620"
    assert row["summary_hash"] == summary_hash(row["canonical_payload"])
    assert row["human_evidence"] == {"mechanism": "agent_param", "human_confirmed": False}
    classified = classify_decisions(
        {
            "approvals": ledger,
            "remaining_approvals": [],
            "lift_approvals": [],
            "dossier_approvals": [],
        },
        {},
    )
    assert next(r for r in classified if r.get("gate") == "pdf_calibration")["decision"] == (
        "rejected"
    )

    # append-only: NEW calibration content for the same section can still be
    # proposed and approved after the rejection
    env = op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "30620", PDF_RECT, anchors=_ops_anchors(real_distance="20")
    )
    assert env["status"] == "ok", env.get("errors")
    env = op_pdf_calibration_approve(str(run_dir), section="30620", reviewer="QC1")
    assert env["status"] == "ok", env.get("errors")
    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    approved = [
        r for r in ledger if r.get("gate") == "pdf_calibration" and r.get("approved") is True
    ]
    assert len(approved) == 1
    assert approved[0]["summary_hash"] != row["summary_hash"]

    assert op_pdf_reject(str(run_dir), "pdf-p0-30620", None, reviewer="QC1")["status"] == "error"
    assert op_pdf_reject(str(run_dir), "pdf-p0-30620", "r", reviewer="human")["status"] == "error"


def test_op_pending_lists_awaiting_gates(tmp_path):
    """D-12/D-13: after propose, pending lists the calibration gate with
    pending_count 1 and the next action; after approve the run is ok with
    nothing pending — read from persisted artifacts only, no state store."""
    from kcs_core.ops import op_pdf_calibration_approve, op_pending

    run_dir, _src = _pdf_calibration_run(tmp_path)
    env = op_pending(str(run_dir))
    assert env["status"] == "paused"
    assert env["data"]["pending_count"] == 1
    item = env["data"]["pending"][0]
    assert item["gate"] == "pdf_calibration"
    assert item["section_id"] == "pdf-p0-30620"
    assert item["action"] == "approve or reject"
    assert item["artifact"].endswith("pdf-p0-30620.json")

    env = op_pdf_calibration_approve(str(run_dir), section="30620", reviewer="QC1")
    assert env["status"] == "ok", env.get("errors")
    env = op_pending(str(run_dir))
    assert env["status"] == "ok"
    assert env["data"] == {"pending_count": 0, "pending": []}


def test_op_pending_locked_run_reports_lock(tmp_path):
    """D-12/D-13: a locked run reports the lock and never a pending list. The
    lock comes from a recorded source whose bytes changed — tabular.json is a
    run artifact, not a recorded source, so tampering it cannot lock a run."""
    from kcs_core.ops import op_pending

    run_dir, src = _pdf_calibration_run(tmp_path)
    src.write_bytes(b"%PDF-1.4 tampered")
    env = op_pending(str(run_dir))
    assert env["status"] == "paused"
    assert env["data"] == "locked"
    assert env["errors"], "the lock reason must be surfaced, never a pending list"


def test_op_host_probe_writes_artifact(tmp_path):
    """D-02/T-08-01: op_host_probe records the caller's honest observation as
    runs/<run>/host_probe.json ({at, ...probe}) guarded by require_run_artifact
    and never derives human_confirmed; an invalid elicitation value returns an
    error envelope naming the allowed values."""
    from kcs_core.ops import op_host_probe
    from kcs_core.run import start_run

    src = tmp_path / "doc.pdf"
    src.write_bytes(b"%PDF-1.4 recorded")
    run_dir = start_run(tmp_path, [src])

    bad = op_host_probe(str(run_dir), {"elicitation": "maybe"})
    assert bad["status"] == "error"
    assert "accept, decline, cancel, error, not_probed" in " ".join(bad["errors"])
    assert not (run_dir / "host_probe.json").exists()

    env = op_host_probe(
        str(run_dir),
        {"elicitation": "error", "client": "antigravity", "detail": "Method not found"},
    )
    assert env["status"] == "ok"
    assert set(env) == {"status", "data", "artifacts", "checkpoints", "errors"}
    stored = json.loads((run_dir / "host_probe.json").read_text(encoding="utf-8"))
    assert stored["elicitation"] == "error"
    assert stored["client"] == "antigravity"
    assert stored["detail"] == "Method not found"
    assert datetime.fromisoformat(stored["at"]).tzinfo is not None


def test_official_pdf_decisions_refuse_locked_run(tmp_path):
    """WR-01: op_pdf_calibration_approve and op_pdf_reject hash-guard the
    recorded sources the way op_pending does — after a source tamper the
    official decision row is refused and approvals.json never gains one."""
    from kcs_core.ops import op_pdf_calibration_approve, op_pdf_reject

    run_dir, src = _pdf_calibration_run(tmp_path)
    src.write_bytes(b"%PDF-1.4 tampered")
    for call in (
        lambda: op_pdf_calibration_approve(str(run_dir), section="30620", reviewer="QC1"),
        lambda: op_pdf_reject(str(run_dir), "30620", "reason", reviewer="QC1"),
    ):
        env = call()
        assert env["status"] == "error"
        assert env["errors"]
    assert not (run_dir / "approvals.json").exists()


def test_op_pending_rejected_calibration_says_repropose(tmp_path):
    """WR-03/D-04: a recorded refusal resolves the current proposal — pending
    offers re-propose, never a second approve/reject of the refused scales;
    freshly proposed (undecided) content still says approve or reject."""
    from kcs_core.ops import op_pdf_calibration_propose, op_pdf_reject, op_pending

    run_dir, src = _pdf_calibration_run(tmp_path)
    env = op_pdf_reject(str(run_dir), "pdf-p0-30620", "wrong scales", reviewer="QC1")
    assert env["status"] == "ok", env.get("errors")
    items = op_pending(str(run_dir))["data"]["pending"]
    assert len(items) == 1
    assert items[0]["gate"] == "pdf_calibration"
    assert items[0]["action"] == "re-propose"

    # NEW calibration content for the same section is undecided again
    env = op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "30620", PDF_RECT, anchors=_ops_anchors(real_distance="25")
    )
    assert env["status"] == "ok", env.get("errors")
    items = op_pending(str(run_dir))["data"]["pending"]
    assert [i["action"] for i in items] == ["approve or reject"]


def _pdf_geometry_run(tmp_path, approve: bool):
    """A run with an approved calibration and a geometry proposal for the
    synthetic tracer PDF section (through the real ops flow); with approve=True
    the geometry token is written too (the D-14 two-step gate)."""
    from kcs_core import pdfimg
    from kcs_core.ops import (
        op_pdf_calibration_approve,
        op_pdf_calibration_propose,
        op_pdf_geometry_approve,
        op_pdf_geometry_propose,
    )
    from kcs_core.run import start_run

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    env = op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "30620", PDF_RECT, anchors=_ops_anchors()
    )
    assert env["status"] == "ok", env.get("errors")
    env = op_pdf_calibration_approve(str(run_dir), section="30620", reviewer="QC1")
    assert env["status"] == "ok", env.get("errors")
    paths = pdfimg.propose_paths(run_dir, src, 0, PDF_RECT)
    ids = {}
    for p in paths:
        pts = [(Decimal(str(x)), Decimal(str(y))) for x, y in p["points"]]
        if not pts:
            continue
        if pts[0] == (Decimal(100), Decimal(500)) and pts[-1] == (Decimal(200), Decimal(500)):
            ids["existing"] = p["id"]
        elif pts[0] == (Decimal(100), Decimal(480)) and pts[-1] == (Decimal(200), Decimal(480)):
            ids["design"] = p["id"]
        elif pts[0] == (Decimal(100), Decimal(500)) and pts[-1] == (Decimal(100), Decimal(480)):
            ids["c1"] = p["id"]
        elif pts[0] == (Decimal(200), Decimal(500)) and pts[-1] == (Decimal(200), Decimal(480)):
            ids["c2"] = p["id"]
    assert len(ids) == 4, ids
    picks = json.dumps(
        [
            {"path_id": ids["existing"], "role": "existing", "confidence": "high"},
            {"path_id": ids["design"], "role": "design", "confidence": "high"},
            {"path_id": ids["c1"], "role": "closure", "confidence": "high"},
            {"path_id": ids["c2"], "role": "closure", "confidence": "high"},
        ]
    )
    env = op_pdf_geometry_propose(str(run_dir), str(src), 0, PDF_RECT, picks, section="30620")
    assert env["status"] == "ok", env.get("errors")
    if approve:
        env = op_pdf_geometry_approve(str(run_dir), section="30620", reviewer="QC1")
        assert env["status"] == "ok", env.get("errors")
    return run_dir, src


def test_op_pending_geometry_action_is_approve(tmp_path):
    """WR-04: pending advertises approve only for the pdf_geometry gate —
    there is no geometry reject path to offer."""
    from kcs_core.ops import op_pending

    run_dir, _src = _pdf_geometry_run(tmp_path, approve=False)
    env = op_pending(str(run_dir))
    item = next(i for i in env["data"]["pending"] if i["gate"] == "pdf_geometry")
    assert item["section_id"] == "pdf-p0-30620"
    assert item["action"] == "approve"


def test_pdf_reject_refuses_when_geometry_approved(tmp_path):
    """WR-04/D-14: while an effective pdf_geometry token covers the section, a
    calibration reject of the SAME approved content is refused and names both
    gates — nothing is appended. NEW calibration content can still be refused
    (D-04)."""
    from kcs_core.ops import (
        op_pdf_calibration_propose,
        op_pdf_reject,
        op_pending,
    )

    run_dir, src = _pdf_geometry_run(tmp_path, approve=True)
    env = op_pdf_reject(str(run_dir), "30620", "scales wrong", reviewer="QC1")
    assert env["status"] == "error"
    errors = " ".join(env["errors"])
    assert "pdf_geometry" in errors and "pdf_calibration" in errors
    ledger = json.loads((run_dir / "approvals.json").read_text(encoding="utf-8"))
    assert not any(
        r.get("gate") == "pdf_calibration" and r.get("approved") is False for r in ledger
    )

    # NEW calibration content is a different hash: the refusal records freely
    env = op_pdf_calibration_propose(
        str(run_dir), str(src), 0, "30620", PDF_RECT, anchors=_ops_anchors(real_distance="25")
    )
    assert env["status"] == "ok", env.get("errors")
    env = op_pdf_reject(str(run_dir), "30620", "still wrong", reviewer="QC1")
    assert env["status"] == "ok", env.get("errors")
    pending = op_pending(str(run_dir))["data"]["pending"]
    assert [i["action"] for i in pending] == ["re-propose"]


def test_resolve_pdf_section_id_without_calibration(tmp_path):
    """WR-05: with no calibration proposal a bare canonical id fails closed
    with the calibrate-first error; the raw name resolves only when a derived
    summary for it already exists, and several matches are refused."""
    import pytest

    from kcs_core.ops import resolve_pdf_section_id
    from kcs_core.pdfimg import PdfImgError

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    with pytest.raises(PdfImgError) as ei:
        resolve_pdf_section_id(run_dir, "30620")
    assert "calibrate first" in str(ei.value)

    summaries = run_dir / "summaries"
    summaries.mkdir()
    (summaries / "pdf-p0-30620.json").write_text("{}", encoding="utf-8")
    assert resolve_pdf_section_id(run_dir, "30620") == "pdf-p0-30620"

    (summaries / "pdf-p1-30620.json").write_text("{}", encoding="utf-8")
    with pytest.raises(PdfImgError) as ei:
        resolve_pdf_section_id(run_dir, "30620")
    assert "several summaries" in str(ei.value)


def test_bare_draft_before_calibrate_fails_closed(tmp_path):
    """WR-05: op_pdf_raster_draft with a bare canonical id and no calibration
    proposal returns the calibrate-first error and writes no orphan
    pdf/drafts/30620.json — the derived pdf-p namespace stays the only one."""
    from kcs_core.ops import op_pdf_raster_draft
    from kcs_core.run import start_run

    src = _synthetic_pdf(tmp_path / "sec.pdf")
    run_dir = start_run(tmp_path, [src])
    env = op_pdf_raster_draft(
        str(run_dir),
        "30620",
        json.dumps([{"line_id": "L1", "points": [[100, 500], [150, 495]], "confidence": "high"}]),
        "antigravity",
    )
    assert env["status"] == "error"
    assert "calibrate first" in " ".join(env["errors"])
    assert not (run_dir / "pdf" / "drafts" / "30620.json").exists()


def test_op_host_probe_missing_run_is_envelope(tmp_path):
    """WR-02: a probe against a run that does not exist returns the five-key
    error envelope naming the run — never an uncaught FileNotFoundError
    traceback."""
    from kcs_core.ops import ENVELOPE_KEYS, op_host_probe

    env = op_host_probe(str(tmp_path / "no-such-run"), {"elicitation": "accept"})
    assert env["status"] == "error"
    assert sorted(env) == sorted(ENVELOPE_KEYS)
    assert "no such run" in " ".join(env["errors"])
    assert not (tmp_path / "no-such-run" / "host_probe.json").exists()
