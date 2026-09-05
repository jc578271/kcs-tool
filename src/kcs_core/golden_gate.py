"""Golden gate (AUD-02, D-05..D-08, GP-1, GP-3): collect every mismatch between
the run's tabular data and BOTH committed golden fixtures, persist an
inspectable report, and refuse official DWG/XLSM writes on a fail.

Design rules:
- The collecting walker never stops at the first divergence
  (compare_to_fixture keeps that Phase 2 contract untouched); it reports every
  mismatched interval, length and the total (D-06).
- The K98 fixture carries lengths + displayed_total but no per-interval
  displayed list; the walker compares only the keys that exist (GP-1).
- Block state lives in the append-only golden_state.json, never in
  run.json.status (GP-3, T-06-03): a later pass with the current fingerprint
  supersedes without erasing fail rows (D-08).
"""

import hashlib
import json
from datetime import datetime
from pathlib import Path

from kcs_core.area import assert_writable
from kcs_core.calc import VolumeError, compute_aea
from kcs_core.golden import GoldenProfile
from kcs_core.result import load_tabular
from kcs_core.run import sha256_file
from kcs_core.tabular import TabularTable

CORE_VERSION = "0.1.0"
POLICY = "2 decimal places, ROUND_HALF_UP"
FIXTURE_NAMES = ("k95_km30620_km30800.json", "k98_km30087_km30220.json")


class GoldenGateError(Exception):
    """Domain error with an errors: list[str] (same shape as StartRunError)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def fixtures_dir() -> Path:
    """Committed fixture directory (repo-local v1)."""
    return Path(__file__).resolve().parents[2] / "tests" / "golden"


def _locators(series: str, from_m, to_m, interval_index) -> list[dict]:
    """Every applicable typed locator, one per domain (D-07). Lift and workbook
    locators are schema-complete with None values until those gates feed the
    report (exercised on AEA data now)."""
    return [
        {
            "domain": "aea",
            "series": series,
            "from_m": str(from_m) if from_m is not None else None,
            "to_m": str(to_m) if to_m is not None else None,
            "interval_index": interval_index,
        },
        {
            "domain": "lift",
            "section_id": None,
            "lift_index": None,
            "side": None,
            "component_id": None,
        },
        {"domain": "workbook", "sheet": None, "ref": None},
    ]


def _row(
    source: str,
    location: str,
    expected_display: str,
    actual_display: str,
    operands: dict,
    formula: str,
    profile_version: str,
    locators: list[dict],
) -> dict:
    """One report row: the GoldenMismatch field set plus typed locators."""
    return {
        "source": source,
        "location": location,
        "expected_display": expected_display,
        "actual_display": actual_display,
        "operands": operands,
        "formula": formula,
        "profile_version": profile_version,
        "policy": POLICY,
        "domain": "aea",
        "locators": locators,
    }


def collect_fixture_mismatches(result, fixture, source: str = "fixture") -> list[dict]:
    """Collect every mismatch between a computed VolumeResult and one committed
    golden fixture: per-interval displayed volumes when the key exists, interval
    lengths when the key exists, always the displayed total. Exact string
    equality after GoldenProfile.round_report — no float closeness, no new
    quantize (D-04). Never raises at the first divergence (D-06)."""
    profile = GoldenProfile()
    series = fixture["series"]
    intervals = result.intervals[series]
    rows: list[dict] = []

    displayed = fixture.get("displayed_intervals")
    if displayed is not None:
        if len(displayed) != len(intervals):
            # zip() alone stops at the shorter list, silently dropping extra or
            # missing intervals (WR-03); the count divergence is its own row.
            rows.append(
                _row(
                    source,
                    f"interval count (fixture {len(displayed)} vs computed {len(intervals)})",
                    f"{len(displayed)} intervals",
                    f"{len(intervals)} intervals",
                    {},
                    result.formula,
                    result.profile_version,
                    _locators(series, None, None, None),
                )
            )
        for i, (interval, expected) in enumerate(zip(intervals, displayed)):
            actual = str(profile.round_report(interval.volume))
            if actual != expected:
                rows.append(
                    _row(
                        source,
                        f"interval {i + 1} ({interval.from_m}-{interval.to_m})",
                        expected,
                        actual,
                        {
                            "L": str(interval.length),
                            "A1": str(interval.a1),
                            "A2": str(interval.a2),
                            "V": str(interval.volume),
                        },
                        result.formula,
                        result.profile_version,
                        _locators(series, interval.from_m, interval.to_m, i),
                    )
                )

    lengths = fixture.get("lengths")
    if lengths is not None:
        if len(lengths) != len(intervals):
            rows.append(
                _row(
                    source,
                    f"length count (fixture {len(lengths)} vs computed {len(intervals)})",
                    f"{len(lengths)} lengths",
                    f"{len(intervals)} lengths",
                    {},
                    result.formula,
                    result.profile_version,
                    _locators(series, None, None, None),
                )
            )
        for i, (interval, expected) in enumerate(zip(intervals, lengths)):
            actual = str(interval.length)
            if actual != str(expected):
                rows.append(
                    _row(
                        source,
                        f"length {i + 1} ({interval.from_m}-{interval.to_m})",
                        str(expected),
                        actual,
                        {"L": actual},
                        result.formula,
                        result.profile_version,
                        _locators(series, interval.from_m, interval.to_m, i),
                    )
                )

    expected_total = fixture["displayed_total"]
    actual_total = str(result.totals_displayed[series])
    if actual_total != expected_total:
        rows.append(
            _row(
                source,
                "report total",
                expected_total,
                actual_total,
                {},
                result.formula,
                result.profile_version,
                _locators(series, None, None, None),
            )
        )
    return rows


def fingerprint(fixture_identities: list[dict]) -> str:
    """sha256 over the profile version, both fixture digests, the core version
    and the policy string — the identity a golden_state row is bound to."""
    payload = {
        "core_version": CORE_VERSION,
        "fixtures": {f["name"]: f["sha256"] for f in fixture_identities},
        "policy": POLICY,
        "profile_version": GoldenProfile.version,
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _append_state(run_dir: Path, fp: str, result: str, at: datetime, report_path: Path) -> Path:
    """Append one golden_state.json row on a result transition. Rows are never
    erased (D-08); a consecutive identical result with the same fingerprint is
    a no-op (the report file was already replaced in place), so the ledger
    records state changes rather than polls — the last row is always the
    current gate state."""
    from kcs_core.dossier import _write_json_atomic  # lazy: avoids the gate<->dossier cycle

    path = run_dir / "golden_state.json"
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
    else:
        state = {"rows": []}
    rows = state.setdefault("rows", [])
    if rows and rows[-1].get("result") == result and rows[-1].get("fingerprint") == fp:
        return path
    rows.append(
        {
            "fingerprint": fp,
            "result": result,
            "at": at.isoformat(),
            "report": str(report_path),
        }
    )
    return _write_json_atomic(path, state)


def verify_golden(run_dir: Path) -> dict:
    """Evaluate BOTH committed golden fixtures (K95 then K98, regardless of the
    run's K class) against the run's persisted tabular data, persist
    golden_report.json (overwriteable sidecar), append golden_state.json on a
    result transition, and return passed/mismatch_count/mismatches/fingerprint/
    report_path. Never writes run.json.status (GP-3, T-06-03)."""
    from kcs_core.dossier import _write_json_atomic  # lazy: avoids the gate<->dossier cycle

    run_dir = Path(run_dir)
    try:
        table = load_tabular(run_dir)
    except FileNotFoundError as e:
        # Fail closed: a run with no ingested tabular data can never pass the
        # gate, and the raw FileNotFoundError must not leak past the domain
        # error mapping in assert_official_writable's callers (D-05).
        raise GoldenGateError(
            [f"no tabular.json in {run_dir}; ingest tabular data before the "
             f"golden gate can verify (D-05)"]
        ) from e
    # AEA math needs ascending chainage; the ingested tabular is already sorted,
    # but a hand-built tabular.json may not be — never let row order flip the
    # covered domain (K95 block before K98 block would read 30620..30220).
    table = TabularTable(
        mapping=table.mapping, rows=sorted(table.rows, key=lambda r: r.station.metres)
    )
    identities: list[dict] = []
    mismatches: list[dict] = []
    for name in FIXTURE_NAMES:
        path = fixtures_dir() / name
        fixture = json.loads(path.read_text(encoding="utf-8"))
        try:
            result = compute_aea(
                table, fixture["range_start"], fixture["range_end"], series=[fixture["series"]]
            )
        except VolumeError as e:
            # A run whose ingested domain cannot cover a fixture (e.g. K95-only
            # data against the K98 fixture) fails closed as a gate error, so
            # lift/dossier callers map it to an error envelope instead of a
            # raw VolumeError traceback (WR: assert_official_writable leaks).
            raise GoldenGateError(
                [f"fixture {name} cannot be evaluated: {e}"]
            ) from e
        identities.append({"name": name, "sha256": sha256_file(path)})
        mismatches.extend(collect_fixture_mismatches(result, fixture, source=name))

    passed = not mismatches
    fp = fingerprint(identities)
    now = datetime.now().astimezone()
    report = {
        "generated_at": now.isoformat(),
        "profile_version": GoldenProfile.version,
        "core_version": CORE_VERSION,
        "policy": POLICY,
        "fixtures": identities,
        "fingerprint": fp,
        "passed": passed,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }
    report_path = _write_json_atomic(run_dir / "golden_report.json", report)
    _append_state(run_dir, fp, "pass" if passed else "fail", now, report_path)
    return {
        "passed": passed,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "fingerprint": fp,
        "report_path": str(report_path),
    }


def assert_official_writable(run_dir: Path, range_id: str | None = None) -> None:
    """Refuse an official DWG/XLSM write until the Phase 3 checkpoint gates pass
    and a FRESH both-fixture golden verify passes inline (D-05, T-06-02) — never
    a cached pass flag (D-08). assert_writable failures propagate as AreaError
    (the caller maps them); a golden fail raises GoldenGateError naming the
    first mismatch, the mismatch count and the report. Never touches
    run.json.status (GP-3)."""
    run_dir = Path(run_dir)
    assert_writable(run_dir, range_id=range_id)
    report = verify_golden(run_dir)
    if report["passed"]:
        return None
    first = report["mismatches"][0]
    raise GoldenGateError(
        [
            f"official write blocked: golden gate failed with "
            f"{report['mismatch_count']} mismatch(es); first: {first['location']} "
            f"expected {first['expected_display']} got {first['actual_display']}; "
            f"see golden_report.json (D-05)"
        ]
    )
