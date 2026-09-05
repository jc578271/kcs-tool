"""Audit pack builder (AUD-01, D-01..D-04): reconstruct the m3 story from
persisted run artifacts only. Never opens a DWG/XLSM/PDF, never recomputes
geometry or AEA, never embeds source bytes — source identity is path, size and
sha256 (D-01, T-06-04, T-06-06). This plan writes only the overwriteable
audit-DRAFT.json while gates are unresolved; the accepted audit.json write is
06-03."""

import json
from decimal import Decimal
from pathlib import Path

from kcs_core.golden import GoldenProfile

SCHEMA_VERSION = 1
POLICY = "2 decimal places, ROUND_HALF_UP"


class AuditError(Exception):
    """Domain error with an errors: list[str] (same shape as StartRunError)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _load(path: Path):
    """Load a UTF-8 JSON artifact; None when absent (tolerate missing files)."""
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _aea_steps(run_dir: Path) -> list[dict]:
    """AEA steps reconstructed from volume.json intervals (L/A1/A2/V/formula/
    profile_version/displayed) — never recomputed (D-04)."""
    volume = _load(run_dir / "volume.json")
    if not volume:
        return []
    profile = GoldenProfile()
    steps: list[dict] = []
    for alias, intervals in (volume.get("intervals") or {}).items():
        for i, iv in enumerate(intervals or []):
            v = Decimal(str(iv["volume"]))
            steps.append(
                {
                    "series": alias,
                    "interval_index": i,
                    "L": str(iv["length"]),
                    "A1": str(iv["a1"]),
                    "A2": str(iv["a2"]),
                    "V": str(v),
                    "formula": volume.get("formula"),
                    "profile_version": volume.get("profile_version"),
                    "displayed": str(profile.round_report(v)),
                    "policy": POLICY,
                }
            )
    return steps


def _checkpoints(run_dir: Path) -> list[str]:
    """Missing or unresolved gates that keep the pack a draft (D-03)."""
    reasons: list[str] = []
    state = _load(run_dir / "golden_state.json")
    rows = state.get("rows") if isinstance(state, dict) else state
    if not rows or rows[-1].get("result") != "pass":
        reasons.append("golden: no passing both-fixture verify (run kcs verify)")
    areas = _load(run_dir / "areas.json")
    if areas is None:
        reasons.append("areas: not computed (no areas.json)")
    elif areas.get("run_status") != "complete":
        reasons.append(f"areas: run_status {areas.get('run_status')}")
    return reasons


def build_audit(run_dir: Path) -> dict:
    """Assemble the audit payload from persisted artifacts and write
    audit-DRAFT.json (atomic, overwriteable). Reads run.json, volume.json,
    areas.json, profile_snapshot.json and golden_state.json only — never a
    source file, never compute_aea/compute_areas (D-01, T-06-04)."""
    from kcs_core.dossier import _write_json_atomic  # lazy: avoids the audit<->dossier cycle

    run_dir = Path(run_dir)
    run = _load(run_dir / "run.json") or {}
    snapshot = _load(run_dir / "profile_snapshot.json")
    payload = {
        "schema_version": SCHEMA_VERSION,
        "kind": "draft",
        "run_id": run.get("run_id"),
        "sources": [
            {
                "path": s.get("path"),
                "size": s.get("size"),
                "sha256": s.get("sha256"),
                "file_type": s.get("file_type"),
                "role": s.get("role"),
            }
            for s in run.get("sources", [])
        ],
        "mapping": {"version": snapshot.get("mapping_version") if snapshot else None},
        "quantities": {"aea": _aea_steps(run_dir)},
        "checkpoints": _checkpoints(run_dir),
    }
    _write_json_atomic(run_dir / "audit-DRAFT.json", payload)
    return payload
