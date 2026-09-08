---
phase: 06
plan: 06-04
subsystem: kcs_core.ops + kcs_cli
tags: [ops-envelope, cli, approvals, d-10, d-11, d-14, run-01, aud-01]
requires:
  - 06-02 ops envelope core (envelope, exit_code, resolve_run, golden gate)
  - 06-03 audit pack classifier vocabulary (gate:action keys, PROVENANCE_FIELDS)
provides:
  - 24 op_* functions covering every business command (start..audit) in kcs_core.ops
  - thin kcs_cli.main: coerce args -> one op_* -> render_envelope
  - D-11 proposal triple (summary, canonical_payload, payload_hash) on proposal ops
  - official approval ops with explicit reviewer enforcement and driver param (default cli)
  - D-14 provenance block via profile.official_provenance on all official tokens
  - confirmed_section_envelope + _chain_ring (lift preview from a confirmed summary)
affects:
  - 06-05 MCP tools (call op_* with driver="mcp"; MCP tool tests stay RED until then)
  - kcs CLI users (--reviewer now required on official approve commands)
tech-stack:
  added: []
  patterns:
    - "ops envelope in / envelope out (D-10): CLI handlers are one-line shims"
    - "proposal/approval split (D-11): generate ops never touch approval ledgers"
    - "shared provenance block (D-14): one helper, every official token"
key-files:
  created: []
  modified:
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_core/lift.py
    - src/kcs_core/dossier.py
    - src/kcs_core/profile.py
    - src/kcs_core/golden_gate.py
    - tests/test_ops.py
    - tests/test_lift.py
    - tests/test_dossier.py
key-decisions:
  - "Token gate/action vocabulary keeps audit classifier keys effective: section gate=lift/action=approve, range gate=range/action=range, manifest action=print_manifest (mirrors the legacy action=gate rule); pdf/promote classify stale exactly like legacy rows because audit._current_hashes carries no key for them"
  - "Reviewer enforcement lives in ops (_official_reviewer_error), not the core token builders: existing direct-core tests keep default reviewer 'human'; CLI/MCP layer is where RUN-01 applies"
  - "op_lift_preview derives the envelope from the confirmed section summary when no explicit ring is given (D-14); bulge arcs flatten to chords (documented ceiling)"
  - "verify_golden fails closed with GoldenGateError on missing tabular.json so gate callers map a domain error instead of leaking FileNotFoundError"
requirements-completed: [RUN-01, AUD-01]
actuals:
  tokens: 21800
  tasks: 3
  commits: 3
duration: 15 min
completed: 2026-09-05
status: complete
---

# Phase 06 Plan 04: Ops Envelope Migration + Split Approvals Summary

Moved all remaining CLI orchestration (lift, remaining, dossier, repair) into `kcs_core.ops` as envelope-in/envelope-out op functions, split every proposal from its approval, and put explicit reviewer provenance on official gates.

## Coverage

| Deliverable | Status | Evidence |
|---|---|---|
| start..repair ops in kcs_core.ops + thin CLI (Task 1) | done | commit 6527b3d; op_start/op_check/op_ingest/op_volume/op_discover/op_confirm/op_areas/op_repair_* + `_cmd_*` one-line shims |
| remaining/lift/dossier ops split as proposal/approval functions (Task 2) | done | commit 83af285; 12 new op functions, `_latest_staging`/`_dossier_counts` helpers |
| D-11 triple + driver param + official reviewer provenance (Task 3) | done | commit 5795a9b; `official_provenance`, `_official_reviewer_error`, `_proposal_triple` |
| Proposal ops return summary/canonical_payload/payload_hash | done | tests/test_ops.py::test_proposal_returns_summary_payload_hash (triple on data AND checkpoints item) |
| Official ops refuse missing or "human" reviewer | done | test_official_approvals_refuse_missing_or_human_reviewer (4 ops x 2 identities, no ledger written) |
| Tokens persist timestamp/driver/core_version/gate/action/summary_text/canonical_payload | done | test_official_token_provenance (driver=mcp, tz-aware timestamp, hash == summary_hash(canonical_payload)) |
| `kcs lift --approve-section` without --reviewer exits 1 | done | test_cli_lift_approve_section_requires_reviewer; --reviewer argparse defaults removed |
| Staging ops run without a reviewer | done | preview/manifest/repair-propose tests pass reviewer-less |
| Plan verification: 7 test files | done | 89 passed (test_ops, test_cli, test_dossier, test_lift, test_golden, test_golden_gate, test_audit) |

## Deviations from Plan

### Auto-fixed Issues (Rule 3 — blocking, in-scope)

**1. golden_gate.verify_golden failed raw on missing tabular.json**
- **Found during:** Task 2 (4 pre-existing failures surfaced by the widened Task 2 verify)
- **Issue:** 06-02 inserted `verify_golden` into `assert_official_writable`, but minimal gate-test runs without tabular.json leaked `FileNotFoundError` past the domain-error mapping: test_write_gate_dossier, test_write_gate_source_and_range, test_commit_one_file, test_cli_lift_commit_ok
- **Fix:** fail closed — wrap `load_tabular` FileNotFoundError in `GoldenGateError` naming the D-05 obligation; `golden_gate.py` + test fixture repair (see 2/3)
- **Files modified:** src/kcs_core/golden_gate.py, tests/test_lift.py, tests/test_dossier.py
- **Commit:** 83af285

**2. Lift gate-test fixtures lacked ingested tabular data**
- **Found during:** Task 2
- **Issue:** same 4 failures: the shared `_make_run_with_sections` fixture predates the golden gate
- **Fix:** `_seed_golden_tabular` helper builds the combined K95+K98 table from the committed golden fixtures via write_tabular
- **Files modified:** tests/test_lift.py
- **Commit:** 83af285

**3. test_dossier monkeypatch target + helper import path moved**
- **Found during:** Task 2
- **Issue:** `test_write_gate_dossier` monkeypatched `d.assert_writable`/`d.verify_golden` (dossier no longer owns them); `test_dossier_counts_agreement` imported `_dossier_counts` from kcs_cli.main (moved to ops in Task 1)
- **Fix:** retarget monkeypatch at `kcs_core.golden_gate.assert_writable`/`verify_golden`; import `_dossier_counts` from `kcs_core.ops`
- **Files modified:** tests/test_dossier.py
- **Commit:** 83af285

## Auth Gates

None.

## Known Stubs

None. `op_lift_commit` writes commit.json instructions only — core never draws a DWG (D-16 by design; the host draws on a save-copy). MCP tool bindings for the proposal ops land in 06-05 and are intentionally RED in tests/test_kcs_mcp.py until then (not in this plan's verify set).

## Self-Check: PASSED

- Commits found: 6527b3d, 83af285, 5795a9b (git log verified)
- Plan verification: `uv run pytest` 89 passed, 0 failed across the 7 plan files
- requirements frontmatter copied verbatim from 06-04-PLAN.md: [RUN-01, AUD-01]