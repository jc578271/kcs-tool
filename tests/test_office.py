"""DOC-01/DOC-02 Wave 0 Excel COM tests: fill_and_recalc byte-copies the
template, writes mapped cells, runs CalculateFull, saves the .xlsm copy, and
leaves the source unmodified; export_pdf honors print areas for the print-set
sheets only (D-02, D-10, D-13).

kcs_core.office is created in 05-04 (fill_and_recalc) and 05-05 (export_pdf).
Both tests import their target inside the function so module collection never
depends on that module; they fail at test runtime until the respective plan
lands. Marked requires_excel; the module-level skipif avoids running in
environments without Excel or pywin32.
"""

import hashlib
import json
import shutil
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures"
PRINT_SET = FIXTURE / "print_set.json"
DUMMY = FIXTURE / "dummy_source.dwg"
GOLDEN = Path(__file__).parent / "golden"
K95_GOLDEN = GOLDEN / "k95_km30620_km30800.json"
K98_GOLDEN = GOLDEN / "k98_km30087_km30220.json"


SAMPLE_ROOT = (
    Path(__file__).resolve().parents[1]
    / "workspaces"
    / "1. chi_lang"
    / "13 Nghiem thu dot 13 Km30+087-Km32+000"
    / "01 Ho so KCS"
)


def _templates_root() -> Path:
    """KCS forms retained inside their owning job workspace."""
    return SAMPLE_ROOT


def _main_templates_root() -> Path | None:
    """Return the known golden-workbook subtree without scanning other jobs."""
    return SAMPLE_ROOT if SAMPLE_ROOT.is_dir() else None


def _golden_sample(k_class: str) -> Path | None:
    """Resolve the exact local K95/K98 golden form; never search other workspaces."""
    names = {
        "K95": ("02 Dap nen K95", "04-1 KCS K95 Km30+620 - Km30+800 dot 13 ok.xlsm"),
        "K98": ("03 Dap K98", "04-1_1 KCS dap K98 Km30087-Km30220 dot 13.xlsm"),
    }
    if k_class not in names:
        return None
    folder, filename = names[k_class]
    sample = SAMPLE_ROOT / folder / filename
    return sample if sample.is_file() else None


def _sample_xlsm(parent_contains: str) -> Path | None:
    """Find a non-lock workbook under the local KCS sample subtree only."""
    if not SAMPLE_ROOT.is_dir():
        return None
    for path in SAMPLE_ROOT.rglob("*.xlsm"):
        if "~$" not in path.name and parent_contains in str(path.parent):
            return path
    return None


def _require_excel() -> None:
    """Skip the current test when Excel/pywin32 is unavailable (I6: the probe
    runs at test time, never at pytest collection, so collecting the suite
    never spawns Excel)."""
    try:
        import win32com.client

        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Quit()
    except Exception:
        pytest.skip("Microsoft Excel / pywin32 not available")


pytestmark = [pytest.mark.requires_excel]


def _has_vba_part(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as z:
            return "xl/vbaProject.bin" in z.namelist()
    except (zipfile.BadZipFile, OSError):
        return False


def test_fill_and_recalc(tmp_path):
    """fill_and_recalc byte-copies the template, opens with UpdateLinks=0,
    writes mapped cells, runs CalculateFull, saves the staging copy as .xlsm,
    and leaves the source template sha256 unchanged (DOC-01, D-02).

    The live path needs a real .xlsm to open in Excel, so a sample K95 .xlsm is
    copied from the local workspace sample tree when present; otherwise the test is
    skipped (Excel is present but no sample template is committed)."""
    from kcs_core.office import fill_and_recalc

    _require_excel()
    sample = _sample_xlsm("Dap nen K95")
    if sample is None:
        pytest.skip("no sample K95 .xlsm under the local workspace sample subtree")

    template = tmp_path / "template.xlsm"
    shutil.copy2(sample, template)
    source_before = hashlib.sha256(template.read_bytes()).hexdigest()

    staging = tmp_path / "out.xlsm"
    fill_and_recalc(template, staging, {"Lýtrinh": {"N4": 30620}})

    # D-02: the source template is byte-identical after the copy-fill
    assert hashlib.sha256(template.read_bytes()).hexdigest() == source_before
    # the filled copy always keeps the .xlsm extension (macros survive)
    assert staging.suffix == ".xlsm"
    assert staging.exists()
    assert staging.stat().st_size > 0


def test_clone_package_parts(tmp_path):
    """After fill_and_recalc the staged copy still carries the source's
    xl/vbaProject.bin package part (when the source has one) and keeps a
    non-empty print_area on each print-set sheet BIA1/DM/PYC/NT/KT/KL
    (DOC-01, D-02). Prefers a K98 sample so vbaProject.bin is present."""
    import openpyxl

    from kcs_core.office import fill_and_recalc

    _require_excel()
    sample = _sample_xlsm("Dap K98") or _sample_xlsm("Dap nen K95")
    if sample is None:
        pytest.skip("no sample .xlsm under the local workspace sample subtree")

    src_has_vba = _has_vba_part(sample)
    template = tmp_path / "t.xlsm"
    shutil.copy2(sample, template)
    staging = tmp_path / "out.xlsm"
    fill_and_recalc(template, staging, {})

    with zipfile.ZipFile(staging) as z:
        names = z.namelist()
    assert ("xl/vbaProject.bin" in names) == src_has_vba

    wb = openpyxl.load_workbook(staging, keep_vba=True, data_only=False)
    try:
        for sheet in ("BIA1", "DM", "PYC", "NT", "KT", "KL"):
            ws = wb[sheet]
            assert ws.print_area, f"{sheet} print area missing"
    finally:
        wb.close()


def test_export_pdf(tmp_path):
    """export_pdf writes a PDF honoring print areas for the print-set sheets in
    the manifest order BIA1 then DM then PYC then NT then KT then KL (DOC-02,
    D-10, D-12, D-13). A real sample .xlsm is used so Excel can open a valid
    workbook; page count and non-empty pages are checked with pymupdf."""
    import fitz

    from kcs_core.office import export_pdf

    _require_excel()
    order = json.loads(PRINT_SET.read_text(encoding="utf-8"))["order"]
    assert order == ["BIA1", "DM", "PYC", "NT", "KT", "KL"]

    sample = _sample_xlsm("Dap nen K95")
    if sample is None:
        pytest.skip("no sample K95 .xlsm under the local workspace sample subtree")

    staged = tmp_path / "staged.xlsm"
    shutil.copy2(sample, staged)
    pdf = tmp_path / "out.pdf"
    export_pdf(staged, pdf, order)

    assert pdf.exists()
    assert pdf.stat().st_size > 0
    pages = fitz.open(pdf)
    # one page per print-set sheet at minimum; blank pages are rejected (D-12)
    assert pages.page_count >= len(order)
    for i in range(pages.page_count):
        assert pages[i].get_text().strip() != ""
    pages.close()


def _station_original(metres: str) -> str:
    """Km30+620 from '30620', Km30+763.93 from '30763.93' (D-12)."""
    km = int(metres.split(".")[0]) // 1000
    return f"Km{km}+{metres[2:]}"


def _minimal_summary(section_id: str, metres: str) -> dict:
    """Minimal confirmed summary (no contested handles) so confirm_section and
    assert_writable reach their target checks (D-03, MAP-04)."""
    return {
        "section_id": section_id,
        "station": {
            "original": _station_original(metres),
            "metres": metres,
            "canonical_id": metres,
        },
        "roles": {"existing": [], "design": [], "as-built": [], "k-boundary": []},
        "closures": [],
        "not_applicable": {"as-built": "no-hc", "k-boundary": "no K"},
        "units": "metres",
        "units_confirmed": True,
        "lobes": [],
        "repairs": [],
        "assignment": {},
        "blocked": False,
        "entities": {},
    }


def _seed_golden_run(tmp_path, fixture, range_id: str):
    """Seed a run exactly the way the write gate reads it (mirror
    tests/test_lift.py): start_run + sections.json + confirmed summary + section
    token (real confirm path) + one preview + lift range token + remaining.json
    + remaining_volume.json (intervals via compute_aea on the golden table)."""
    from kcs_core.calc import compute_aea
    from kcs_core.lift import range_approval_token
    from kcs_core.profile import confirm_section
    from kcs_core.result import write_lift_approvals, write_tabular
    from kcs_core.run import start_run
    from tests.test_golden import _table_from_fixture

    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    src = tmp_path / "dummy_source.dwg"
    src.write_bytes(DUMMY.read_bytes())
    run_dir = start_run(tmp_path, [src])

    first_metres = fixture["stations"][0]["metres"]
    sections = [
        {
            "section_id": range_id,
            "station": {
                "original": _station_original(first_metres),
                "metres": first_metres,
                "canonical_id": first_metres,
            },
            "confidence": "unique",
            "entities": [],
            "blocked": False,
            "block_reason": "",
            "evidence": {},
        }
    ]
    (run_dir / "sections.json").write_text(
        json.dumps({"sections": sections}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    confirm_section(run_dir, _minimal_summary(range_id, first_metres))
    (run_dir / "previews").mkdir(parents=True, exist_ok=True)
    (run_dir / "previews" / f"{range_id}.json").write_text(
        json.dumps({"section_id": range_id, "components": []}, ensure_ascii=False),
        encoding="utf-8",
    )
    write_lift_approvals(run_dir, range_approval_token(run_dir, range_id))

    rows = [
        {
            "station": {
                "original": _station_original(st["metres"]),
                "metres": st["metres"],
                "canonical_id": st["metres"],
            },
            "remaining_after_current": st["area"],
            "status": "ok",
        }
        for st in fixture["stations"]
    ]

    # CR-01 live shape: remaining.json is the whole ingested table, not the
    # range-clipped slice — reconcile_run clips volumes only. One row below
    # the requested range and one above, so a fill without the closed-interval
    # clip would write an out-of-range station into Lýtrinh N4.
    def _extra_station(metres: str) -> dict:
        return {
            "station": {
                "original": _station_original(metres),
                "metres": metres,
                "canonical_id": metres,
            },
            "remaining_after_current": "0",
            "status": "ok",
        }

    below = str(int(Decimal(fixture["stations"][0]["metres"])) - 100)
    above = str(int(Decimal(fixture["stations"][-1]["metres"])) + 100)
    rows.insert(0, _extra_station(below))
    rows.append(_extra_station(above))
    (run_dir / "remaining.json").write_text(
        json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # D-05: official writes require ingested tabular data, and the write gate
    # verifies BOTH golden fixtures against the run's tabular — so the seeded
    # tabular must cover both golden domains (as a real full-CSV run does).
    combined = json.loads(K95_GOLDEN.read_text(encoding="utf-8"))
    k98_fixture = json.loads(K98_GOLDEN.read_text(encoding="utf-8"))
    combined["stations"] = sorted(
        combined["stations"] + k98_fixture["stations"],
        key=lambda s: Decimal(s["metres"]),
    )
    table = _table_from_fixture(combined)
    write_tabular(run_dir, table)
    result = compute_aea(table, fixture["range_start"], fixture["range_end"])
    intervals = [
        {
            "from_m": str(i.from_m),
            "to_m": str(i.to_m),
            "length": str(i.length),
            "a1": str(i.a1),
            "a2": str(i.a2),
            "volume": str(i.volume),
        }
        for i in result.intervals["design"]
    ]
    (run_dir / "remaining_volume.json").write_text(
        json.dumps(
            {"intervals": {"remaining_after_current": intervals}},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return run_dir


def test_fill_dossier_golden(tmp_path):
    """Live golden-fill acceptance (SC-1): fill_dossier on a seeded golden-range
    run against the real K95 and K98 samples returns a staged .xlsm, writes a
    clean cell_diff.json, leaves the source sample sha256 unchanged, and keeps
    the print areas (and, for K98, xl/vbaProject.bin) in the staged clone.

    Both arms skip (never fail) when Excel or the samples are absent."""
    import openpyxl

    from kcs_core.dossier import fill_dossier

    _require_excel()
    order = json.loads(PRINT_SET.read_text(encoding="utf-8"))["order"]

    arms = [
        ("K95", K95_GOLDEN, "sec-30620", "Km30+620", "Km30+800"),
        ("K98", K98_GOLDEN, "sec-30087", "Km30+087", "Km30+220"),
    ]
    for k_class, fixture_path, range_id, start, end in arms:
        sample = _golden_sample(k_class)
        if sample is None:
            pytest.skip(f"no golden {k_class} sample under the local workspace sample subtree")
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        workspace = tmp_path / k_class
        run_dir = _seed_golden_run(workspace, fixture, range_id)
        source_root = _main_templates_root()
        assert source_root is not None
        local_template = workspace / "template-source" / sample.relative_to(source_root)
        local_template.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sample, local_template)
        source_before = hashlib.sha256(sample.read_bytes()).hexdigest()

        staging = fill_dossier(
            run_dir, range_id, k_class, start, end,
            templates_root=workspace,
        )

        # staged .xlsm with a DIAGNOSTIC-prefixed name
        assert staging.suffix == ".xlsm"
        assert staging.name.startswith("DIAGNOSTIC")
        assert staging.exists()
        assert staging.stat().st_size > 0

        # clean cell_diff
        diff = json.loads((run_dir / "dossier" / "cell_diff.json").read_text(encoding="utf-8"))
        assert diff["count"] == 0, diff["diffs"]
        assert diff["diffs"] == []

        # source sample untouched
        assert hashlib.sha256(sample.read_bytes()).hexdigest() == source_before

        # print areas survive on the six print-set sheets
        wb = openpyxl.load_workbook(staging, keep_vba=True, data_only=False)
        try:
            for sheet in order:
                assert wb[sheet].print_area, f"{sheet} print area missing"
            # CR-01: the staged band starts at the requested range start, not
            # the prepended out-of-range station (K95 30620, K98 30087)
            assert wb["Lýtrinh"]["N4"].value == int(fixture["stations"][0]["metres"])
        finally:
            wb.close()

        # K98 carries VBA; the fill must keep it
        if k_class == "K98":
            with zipfile.ZipFile(staging) as z:
                assert "xl/vbaProject.bin" in z.namelist()


def test_page_count_agreement(tmp_path):
    """Gap 10 (DOC-02): on the real golden sample, the exported PDF's
    _pdf_page_count equals the manifest's expected sum of per-sheet page_count
    values from inspect_print_layout — both halves of the page-count agreement
    count the same physical pages. Skips (never fails) when Excel or the sample
    is absent."""
    import kcs_core.dossier as d

    from kcs_core.office import export_pdf
    from kcs_core.run import start_run

    _require_excel()
    sample = _golden_sample("K95")
    if sample is None:
        pytest.skip("no golden K95 sample under the local workspace sample subtree")

    run_dir = start_run(tmp_path, [DUMMY])
    staged = tmp_path / "staged.xlsm"
    shutil.copy2(sample, staged)
    manifest = d.build_manifest(run_dir, staged, sample)
    expected = sum(int(s.get("page_count") or 0) for s in manifest["sheets"])
    pdf = tmp_path / "out.pdf"
    export_pdf(staged, pdf, manifest["order"])
    assert d._pdf_page_count(pdf) == expected
