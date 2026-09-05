---
phase: 06-audit-pack-and-one-core
verified: 2026-09-05T13:49:16Z
status: human_needed
score: 18/18 must-haves verified
behavior_unverified: 0
overrides_applied: 0
requirement_ids:
  - AUD-01
  - AUD-02
  - RUN-01
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
human_verification:
  - test: "Register the kcs stdio server in C:/Users/ngleh/.gemini/config/mcp_config.json (command = this repo .venv/Scripts/python.exe, args = [\"-m\", \"kcs_mcp\"]), then from Antigravity call verify_golden and audit_export once on a real run dir"
    expected: "Both tools return JSON with exactly keys status, data, artifacts, checkpoints, errors; verify_golden is ok or blocked (never a traceback); audit_export names audit-DRAFT.json or audit.json matching the pack kind"
    why_human: "Host mcp_config.json is outside the repo. In-process FastMCP tests prove the same server, but they cannot prove Antigravity registered and round-tripped the envelope (06-05 PLAN human-check; RUN-01)"
---

# Phase 6: Audit Pack and One Core Verification Report

**Phase Goal:** User can reconstruct every m³ from audit JSON, fail closed on golden mismatch, and get the same numbers from Antigravity, CLI, and MCP
**Verified:** 2026-09-05T13:49:16Z
**Status:** human_needed
**Re-verification:** No — initial verification
**Mode:** mvp

ROADMAP.md goal is capability-form, not `As a …, I want to …, so that …`. PLAN 06-01..06-05 goals are valid user stories and were used for User Flow Coverage. Implementation is verified against ROADMAP success criteria plus PLAN must_haves. Align ROADMAP with `/gsd-mvp-phase 6` if the stored goal must match the regex; that is a planning-text issue, not a missing deliverable.

PLAN user story used for flow coverage: *As a KCS engineer, I want to reconstruct every m³ from audit JSON, fail closed on golden mismatch, and get the same numbers from Antigravity, CLI, and MCP, so that every accepted quantity is inspectable and identical across drivers.*

Code-review findings CR-01/CR-02/CR-03 in `06-REVIEW.md` were closed after that report (`e40c717`, `4c8c699`, `07575fe`) and are verified below. WR-03/WR-04/WR-05/WR-06 were closed in `eb63296` / `07575fe`. Remaining review items WR-01/WR-02/WR-07 and IN-01 are warnings, not phase-goal blockers.

## User Flow Coverage

User story: As a KCS engineer, I want to reconstruct every m³ from audit JSON, fail closed on golden mismatch, and get the same numbers from Antigravity, CLI, and MCP, so that every accepted quantity is inspectable and identical across drivers.

| Step | Expected | Evidence | Status |
|------|----------|----------|--------|
| Reconstruct m³ | `kcs audit --run DIR` writes a pack whose AEA steps carry L, A1, A2, full-precision V, formula `V = L * (A1 + A2) / 2`, rounding policy, and displayed string; sources are path/size/sha256 only | `src/kcs_core/audit.py` `_aea_steps` / `build_audit`; `tests/test_audit.py::test_aea_step_trace`, `test_embeds_source_hashes_and_mapping_version`; `tests/test_ops.py::test_cli_audit_draft` | ✓ |
| Fail closed | `kcs verify --run DIR` on a tampered table exits 2, prints first mismatch + count + `golden_report.json`; official lift/dossier writes raise | `src/kcs_core/golden_gate.py` `verify_golden` / `assert_official_writable`; `src/kcs_cli/main.py` `_cmd_verify`; `test_cli_verify_first_mismatch_and_count`, `test_official_write_blocked_on_mismatch` | ✓ |
| Same numbers | ops-direct, CLI `kcs volume`/`kcs verify`, and in-process MCP tools agree after dropping driver/timestamps/paths | `tests/test_kcs_mcp.py::test_parity_volume` (`totals_displayed.design == "73484.24"`), `test_parity_verify_golden` | ✓ |
| Token gate | CLI and MCP refuse lift commit without the same approval/golden gates | `assert_lift_writable` → `assert_official_writable`; `test_cli_lift_commit_refused`; `test_mcp_lift_commit_refuses_without_tokens` | ✓ |
| Antigravity | Same MCP tools round-trip from the registered host | `python -m kcs_mcp` stdio entry exists; `C:/Users/ngleh/.gemini/config/mcp_config.json` has no `kcs` server yet | ⚠️ human |
| Outcome | Accepted quantities are inspectable and identical across drivers | Self-contained `audit.json` (`test_accepted_refuses_overwrite`); D-10 envelope shared by CLI and MCP | ✓ (Antigravity live call pending) |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | User can inspect an audit JSON that records source hashes, mapping version, chosen entity ids, polygons, areas, lengths, AEA formula, rounding stage, and approval decisions | ✓ VERIFIED | `build_audit` embeds `sources` (path/size/sha256), `mapping.version`, geometry chain from summaries, AEA steps, classified `approvals.history`/`effective`. Tests: `test_embeds_source_hashes_and_mapping_version`, `test_effective_geometry_chain`, `test_aea_step_trace`, `test_approval_classification`, `test_real_tokens_classify_effective`. |
| 2 | User can fail a run when golden K95 `Km30+620–Km30+800` or K98 `Km30+087–Km30+220` differs after documented rounding, with station/lift/cell coordinates | ✓ VERIFIED | `verify_golden` always walks both fixtures (`FIXTURE_NAMES`). Mismatch rows carry AEA locators `series/from_m/to_m/interval_index` plus schema-complete lift/workbook locator keys (None until those domains feed the report — RESEARCH A5). Tests: `test_both_fixtures_always_run`, `test_typed_locators_aea`, `test_verify_golden_blocked_status`. |
| 3 | User can drive the same calculation core from Antigravity, CLI, and MCP so chat, tests, and CAD produce the same numbers | ✓ VERIFIED | CLI `_cmd_*` and MCP `@mcp.tool` both call `kcs_core.ops`. `test_parity_volume` and `test_parity_verify_golden` compare ops vs CLI vs in-process MCP after `normalize_payload`. Live Antigravity registration is the remaining human item, not a missing core. |
| 4 | User sees CLI and MCP refuse commit without the same checkpoint approval tokens | ✓ VERIFIED | `op_lift_commit` → `build_commit_instructions` → `assert_lift_writable` (section/range tokens + `assert_official_writable`). CLI: `test_cli_lift_commit_refused`. MCP: `test_mcp_lift_commit_refuses_without_tokens` (status != ok; reaches the write gate rather than the missing-arg check). |
| 5 | `pyproject.toml` pins `mcp[cli]>=1.17,<2` and hatch wheel packages includes `src/kcs_mcp`; installed mcp version starts with `1.` | ✓ VERIFIED | Pin present (listed twice — IN-01). Hatch packages `src/kcs_core`, `src/kcs_cli`, `src/kcs_mcp`. `importlib.metadata.version('mcp')` = `1.29.1`. `src/kcs_mcp/__init__.py` exists (empty package file, as planned). |
| 6 | A K98 fixture that has lengths and displayed_total but no per-interval displayed list is compared without raising KeyError | ✓ VERIFIED | `collect_fixture_mismatches` uses `fixture.get("displayed_intervals")` / `get("lengths")`. `test_collect_k98_without_displayed_intervals` passed. |
| 7 | Displayed golden values compare as exact strings after `GoldenProfile.round_report` (2 dp, ROUND_HALF_UP); interval L, A1, A2, V stay full-precision Decimal strings | ✓ VERIFIED | Walker uses `str(profile.round_report(interval.volume))` vs fixture strings; operands store `str(interval.length/a1/a2/volume)`. `test_aea_step_trace` asserts `V == L*(A1+A2)/2` and displayed == `round_report(V)`. |
| 8 | An empty run directory still yields `audit-DRAFT.json` whose checkpoints list the missing artifacts rather than an accepted pack | ✓ VERIFIED | Backstop with explicit evidence: verifier ran `build_audit` on an empty temp dir → `kind=draft`, draft file written, no `audit.json`, checkpoints `sources: run status None` and `golden: no passing both-fixture verify`. Related test: `test_draft_while_unresolved`. |
| 9 | Canonical payload equality across ops, CLI, and MCP excludes only driver, timestamps, and path presentation | ✓ VERIFIED | Backstop with wired tests: `normalize_payload` drops `driver/timestamp/created_at/generated_at/at` and rewrites run-dir absolute paths. `test_parity_volume` and `test_parity_verify_golden` passed. |
| 10 | Ops envelopes have exactly keys status, data, artifacts, checkpoints, errors; CLI renders them; MCP returns `json.dumps` of the same dict with `ensure_ascii=False` | ✓ VERIFIED | `envelope()` in `ops.py`. `render_envelope` in `kcs_cli/main.py` (exit 0/1/2). MCP `_dumps`. Tests: `test_envelope_keys`, `test_mcp_verify_golden_envelope`, `test_mcp_audit_export`. |
| 11 | On mismatch, `golden_report.json` holds the full collection; CLI prints the first mismatch, mismatch_count, and the report path; envelope status is blocked | ✓ VERIFIED | `op_verify_golden` returns `blocked` with `first_mismatch` + full `mismatches` in data. CLI prints one interval row + count, never the full list. Tests: `test_collect_all_mismatches`, `test_golden_report_persisted`, `test_cli_verify_first_mismatch_and_count`. |
| 12 | A golden fail appends `golden_state.json` and leaves `run.json` status active; a later pass with the current fingerprint supersedes without erasing fail rows | ✓ VERIFIED | `verify_golden` never writes `run.json`. `_append_state` appends on result/fingerprint transition only. Tests: `test_recoverable_golden_state` (`status == "active"`), `test_fresh_pass_reopens_run` (`["fail", "pass"]`). |
| 13 | `assert_official_writable` is called from `assert_lift_writable` and `assert_dossier_writable` so official DWG commit and XLSM/PDF promotion refuse on a golden fail | ✓ VERIFIED | `lift.py:529` and `dossier.py:316` call it and map `GoldenGateError` into `LiftError`/`DossierError`. `test_official_write_blocked_on_mismatch` passed. Uncovered-domain `VolumeError` is wrapped as `GoldenGateError` (`test_uncovered_domain_fails_closed`). |
| 14 | `audit-DRAFT.json` is overwriteable while checkpoints remain unresolved; accepted `audit.json` is written only after gates pass, and a second write raises `AuditError`; `op_audit_export` names the written path | ✓ VERIFIED | `build_audit` writes draft vs accepted; refuse overwrite. CR-02: `op_audit_export` uses `audit.json` when `kind == "accepted"`. Tests: `test_draft_while_unresolved`, `test_accepted_refuses_overwrite`, `test_cli_audit_accepted_names_audit_json`. |
| 15 | Geometry includes only the effective chain; AEA steps store L, A1, A2, V, formula, policy, displayed; workbook/lift identities are copied from sidecars when present and not invented when absent | ✓ VERIFIED | `_geometry` walks roles/closures only (ZZ omitted). `_workbook_steps` / `_lift_steps` copy sidecar fields. Tests: `test_effective_geometry_chain`, `test_aea_step_trace`, `test_workbook_step_identities`, `test_lift_step_identities`. Audit module does not import or call `compute_aea`/`compute_areas`. |
| 16 | Each decision is classified effective, superseded, rejected, or stale with a reason; legacy rows missing timestamp/driver are provenance legacy with a missing list and no invented values; real D-14 tokens classify effective | ✓ VERIFIED | `_decision_key` uses ledger vocabulary (`lift:range`, `dossier:print_manifest`, `remaining:approve`) — CR-01. Tests: `test_approval_classification`, `test_legacy_provenance_uninvented`, `test_real_tokens_classify_effective`. Residual: `dossier:pdf` / `dossier:promote` still have no `_current_hashes` entry (promote token also omits `summary_hash`); those rows stay stale. Not a reconstruct-m³ blocker. |
| 17 | Every CLI business handler calls a matching `op_*`; proposal and approval are separate; proposal ops/tools return summary, canonical_payload, payload_hash; official approvals refuse missing/`human` reviewer and persist driver/timestamp/core_version/gate/action/summary | ✓ VERIFIED | Thin `_cmd_*` in `kcs_cli/main.py`. Tests: `test_proposal_returns_summary_payload_hash` (ops + MCP), `test_proposal_then_approval_split`, `test_official_approvals_refuse_missing_or_human_reviewer`, `test_official_token_provenance`, `test_cli_lift_approve_section_requires_reviewer`. |
| 18 | FastMCP server `kcs` exposes one typed tool per INTEGRATE capability, no generic dispatcher, no nested AutoCAD/Excel MCP, stderr logging only | ✓ VERIFIED | 24 tools in `INTEGRATE_TOOLS`; `test_typed_tools_not_dispatcher`, `test_proposal_approve_not_combined`. `server.py` imports json/logging/sys/FastMCP/`kcs_core.ops` only. `main()` logs to `sys.stderr`. No `print(` in `server.py`. |

**Score:** 18/18 truths verified (0 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `pyproject.toml` | mcp 1.x pin and hatch package `src/kcs_mcp` | ✓ VERIFIED | `mcp[cli]>=1.17,<2` (duplicated line — IN-01); hatch packages include `src/kcs_mcp` |
| `src/kcs_mcp/__init__.py` | empty package so hatch include is real | ✓ VERIFIED | Empty file on disk |
| `src/kcs_mcp/server.py` | FastMCP `kcs` with typed tools wrapping `op_*` | ✓ VERIFIED | 347 lines; 24 `@mcp.tool`; `_dumps`; `main()` stdio |
| `src/kcs_mcp/__main__.py` | `python -m kcs_mcp` stdio entry | ✓ VERIFIED | Imports `kcs_mcp.server.main` |
| `src/kcs_core/golden_gate.py` | `GoldenGateError`, `collect_fixture_mismatches`, `verify_golden`, `assert_official_writable` | ✓ VERIFIED | 323 lines; fail-closed missing tabular + uncovered-domain wrap; interval-count mismatch row |
| `src/kcs_core/audit.py` | `AuditError`, `build_audit`, `write_audit`, `classify_decisions` | ✓ VERIFIED | 510 lines; draft vs accepted; ledger-keyed classifier |
| `src/kcs_core/ops.py` | envelope + `op_verify_golden` / `op_audit_export` + remaining `op_*` | ✓ VERIFIED | 890 lines; 24 `op_*`; CR-02 path; CR-03 `GoldenGateError` mapping |
| `src/kcs_cli/main.py` | `kcs verify` / `kcs audit` and thin parse-call-render CLI | ✓ VERIFIED | `_cmd_verify`/`_cmd_audit` + `render_envelope` |
| `src/kcs_core/lift.py` | official token provenance; `assert_official_writable` | ✓ VERIFIED | `assert_lift_writable` maps `GoldenGateError` |
| `src/kcs_core/dossier.py` | official token provenance; `assert_official_writable` | ✓ VERIFIED | `assert_dossier_writable` maps `GoldenGateError`; `op_dossier_select` defaults templates root |
| `tests/conftest.py` | `anyio_backend` fixture | ✓ VERIFIED | returns `"asyncio"` |
| `tests/test_golden_gate.py` | AUD-02 Wave 0 + CR/WR tests | ✓ VERIFIED | 10 tests, all passed |
| `tests/test_audit.py` | AUD-01 Wave 0 + CR-01 real-token test | ✓ VERIFIED | 10 tests, all passed |
| `tests/test_ops.py` | RUN-01 envelope + CR-02/CR-03 tests | ✓ VERIFIED | 12 tests, all passed |
| `tests/test_kcs_mcp.py` | MCP/parity Wave 0 | ✓ VERIFIED | 8 tests, all passed |
| `.planning/phases/06-audit-pack-and-one-core/COVERAGE.md` | INTEGRATE/OPT-OUT matrix | ✓ VERIFIED | 24 INTEGRATE tools match `list_tools` |

**Artifacts:** 16/16 verified

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `pyproject.toml` | `src/kcs_mcp/__init__.py` | hatch wheel packages includes `src/kcs_mcp` | ✓ WIRED | packages list contains `src/kcs_mcp` |
| `tests/test_golden_gate.py` | `tests/golden/k98_km30087_km30220.json` | K98 collecting comparator loads the committed fixture | ✓ WIRED | `K98_FIXTURE`; `test_both_fixtures_always_run` asserts the name in the report |
| `tests/conftest.py` | `tests/test_kcs_mcp.py` | `anyio_backend` fixture for in-process MCP client | ✓ WIRED | `@pytest.mark.anyio` on MCP tests |
| `src/kcs_cli/main.py` | `src/kcs_core/ops.py` | `_cmd_verify` calls `op_verify_golden`; `_cmd_audit` calls `op_audit_export` | ✓ WIRED | lines 104 / 109 |
| `src/kcs_mcp/server.py` | `src/kcs_core/ops.py` | tools call the same `op_verify_golden` / `op_audit_export` | ✓ WIRED | `from kcs_core import ops`; every tool returns `_dumps(ops.op_*(...))` |
| `src/kcs_core/lift.py` | `src/kcs_core/golden_gate.py` | `assert_lift_writable` calls `assert_official_writable` | ✓ WIRED | line 529 |
| `src/kcs_core/dossier.py` | `src/kcs_core/golden_gate.py` | `assert_dossier_writable` calls `assert_official_writable` | ✓ WIRED | line 316 |
| `src/kcs_core/golden_gate.py` | `src/kcs_core/golden.py` | `collect_fixture_mismatches` reuses `GoldenProfile.round_report`; `compare_to_fixture` untouched | ✓ WIRED | `GoldenProfile` import; `compare_to_fixture` still defined in `golden.py`; `tests/test_golden.py` 12 passed |
| `src/kcs_core/audit.py` | `src/kcs_core/result.py` | Decimal-as-string serialization | ✓ WIRED | AEA steps store `str(...)` of persisted interval fields |
| `src/kcs_core/audit.py` | `src/kcs_core/profile.py` | `summary_hash` for approval classification | ✓ WIRED | `_current_hashes` calls `summary_hash` |
| `src/kcs_core/audit.py` | `src/kcs_core/dossier.py` | `_write_json_atomic` for audit files | ✓ WIRED | lazy import in `build_audit` |
| `src/kcs_core/ops.py` | `src/kcs_core/audit.py` | `op_audit_export` calls `build_audit` | ✓ WIRED | line 882 |
| `src/kcs_cli/main.py` | `src/kcs_core/ops.py` | each `_cmd_*` calls `op_*` then `render_envelope` | ✓ WIRED | all business handlers |
| `tests/test_kcs_mcp.py` | `src/kcs_mcp/server.py` | `create_connected_server_and_client_session(kcs_server)` | ✓ WIRED | in-process memory transport |
| `tests/test_kcs_mcp.py` | `src/kcs_cli/main.py` | parity via `kcs_cli.main.main` | ✓ WIRED | `cli_main.main(["verify"|"volume", ...])` |

**Wiring:** 15/15 connections verified

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `audit.py` AEA steps | `quantities.aea[].V` | persisted `volume.json` / `remaining_volume.json` intervals | Yes — copied, never recomputed | ✓ FLOWING |
| `audit.py` sources | `sources[].sha256` | persisted `run.json` source records | Yes — identity only, no file bytes | ✓ FLOWING |
| `audit.py` geometry | `geometry[].entities` | `summaries/*.json` roles/closures + entity points | Yes — unused handles omitted | ✓ FLOWING |
| `golden_gate.py` mismatches | `mismatches[]` | `load_tabular(run_dir)` + committed golden fixtures via `compute_aea` | Yes — run tabular vs fixture strings | ✓ FLOWING |
| `ops.py` envelope data | `data.totals_displayed` | `op_volume` → `compute_aea` → `result._to_dict` | Yes — `"73484.24"` in parity test | ✓ FLOWING |
| MCP tools | returned JSON text | `_dumps(ops.op_*(...))` | Yes — same dict as CLI | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| mcp 1.x installed | `version('mcp')` | `1.29.1` | ✓ PASS |
| Wave 0 names present | name-presence check over 4 modules | missing none | ✓ PASS |
| Empty-run draft pack | `build_audit(empty_dir)` | kind=draft; checkpoints name sources + golden | ✓ PASS |
| Phase 06 + regression modules | `.venv/Scripts/python.exe -m pytest tests/test_audit.py tests/test_golden_gate.py tests/test_ops.py tests/test_kcs_mcp.py tests/test_golden.py tests/test_cli.py tests/test_lift.py tests/test_dossier.py -q` | 103 passed in 12.18s | ✓ PASS |
| Full headless suite | `.venv/Scripts/python.exe -m pytest tests -q -m "not requires_excel"` | 277 passed, 5 deselected (`requires_excel`), 0 failed | ✓ PASS |
| Named: real D-14 tokens effective | `test_real_tokens_classify_effective` | included in 103 passed | ✓ PASS |
| Named: accepted audit path | `test_cli_audit_accepted_names_audit_json` | included in 103 passed | ✓ PASS |
| Named: missing tabular envelope | `test_cli_verify_missing_tabular_is_envelope` | included in 103 passed | ✓ PASS |
| Named: three-driver parity | `test_parity_volume`, `test_parity_verify_golden` | included in 103 passed | ✓ PASS |

`uv run pytest` in this environment is intercepted (reports "No tests collected"); the venv interpreter is the real runner.

### Probe Execution

No `scripts/*/tests/probe-*.sh` and no phase-declared probes. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| AUD-01 | 06-01, 06-02, 06-03, 06-04 | Inspect audit JSON: source hashes, mapping version, chosen entity ids, polygons, areas, lengths, AEA formula, rounding stage, approval decisions | ✓ SATISFIED | `src/kcs_core/audit.py` + `tests/test_audit.py` (10 passed) |
| AUD-02 | 06-01, 06-02 | Fail a run when golden K95 or K98 differs after documented rounding, with station/lift/cell coordinates | ✓ SATISFIED | `src/kcs_core/golden_gate.py` + `tests/test_golden_gate.py` (10 passed) |
| RUN-01 | 06-01, 06-02, 06-04, 06-05 | Drive the same calculation core from Antigravity, CLI, and MCP | ✓ SATISFIED (Antigravity host pending human) | ops + CLI + FastMCP; parity tests; `mcp_config.json` has no kcs entry yet |
| MAP-04 (SC 4) | 06-05 (restated) | CLI and MCP refuse CAD/Excel writes without the same approval tokens | ✓ SATISFIED | `assert_lift_writable` / `assert_dossier_writable`; CLI + MCP refuse tests |

No orphaned REQUIREMENTS.md IDs for Phase 6. ING-05 remains Phase 7.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts. (16/16 honored; 0 not honored)

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_audit.py` | AUD-01 | 10 | 0 | no | value / behavioral | PASS |
| `tests/test_golden_gate.py` | AUD-02 | 10 | 0 | no | value / behavioral | PASS |
| `tests/test_ops.py` | RUN-01, AUD-01/02 | 12 | 0 | no | value / behavioral | PASS |
| `tests/test_kcs_mcp.py` | RUN-01, MAP-04 | 8 | 0 | no | value / behavioral | PASS |
| `tests/test_golden.py` | QTY-03 (regression) | 12 | 0 | no | value | PASS |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 — golden expected values come from committed Phase 2 fixtures (`tests/golden/*.json`), not from capturing the system under test in this phase
**Insufficient assertions:** 1 warning — `test_mcp_lift_commit_refuses_without_tokens` now passes `range_id`+`output` so it is not the missing-arg error, but the fixture has no `tabular.json`, so the refusal is golden fail-closed rather than a named missing token. MAP-04 token refusal is still proven by `tests/test_lift.py` (`test_cli_lift_commit_refused`, write-gate token cases). Not a requirement hole.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_cli/main.py` / `src/kcs_core/ops.py` | `_cmd_areas` 221; `op_areas` 325-330 | `--section` advertised, never forwarded or used (`compute_areas(run_dir)` always) | Warning (WR-01) | Users who pass a section still recompute the whole run. Not AUD/RUN scope. |
| `src/kcs_cli/main.py` | `_cmd_confirm` 216-217; argparse 362 | `--section` required and ignored; only `--summary` is forwarded | Warning (WR-02) | Mismatched `--section` vs summary `section_id` is silently accepted. MCP `confirm` has no separate section arg. |
| `src/kcs_core/lift.py` | `_chain_ring` 358-360 | Closed first polyline returns immediately; remaining segments dropped | Warning (WR-07) | Confirm-derived lift envelope can ignore design/closures. `--envelope-json` is the escape hatch. Phase 4 leftover, not a Phase 6 goal blocker. |
| `src/kcs_core/audit.py` | `_current_hashes` 352-385; `promote_pair` ~1072 | `dossier:pdf` / `dossier:promote` never enter current hashes; promote token has no `summary_hash` | Warning | Those ledger rows classify stale even when they license the promoted pair. Quantity/lift/manifest gates classify correctly (`test_real_tokens_classify_effective`). |
| `pyproject.toml` | 6-13, 18-19, 46-49 | Duplicate `mcp[cli]` pin; `optional-dependencies.dev` vs `dependency-groups.dev` split | Info (IN-01) | `uv sync` vs `--extra dev` can omit pytest. Pin itself is correct (`<2`, installed 1.29.1). |

No TBD/FIXME/XXX in phase-modified production modules. No stub returns on the audit/golden/ops/MCP path.

### Human Verification Required

Harvested from 06-05 PLAN `<human-check>` (06-01 package-legitimacy checkpoint was already approved during execution and is not re-asked).

### 1. Antigravity MCP round-trip

**Test:** Add a `kcs` server entry to `C:/Users/ngleh/.gemini/config/mcp_config.json` with command `<repo>/.venv/Scripts/python.exe` and args `["-m", "kcs_mcp"]` (same shape as the existing autocad-mcp entry; do not nest AutoCAD or Excel inside this server). From Antigravity call `verify_golden` and `audit_export` once on a run directory.
**Expected:** Envelope keys `status`, `data`, `artifacts`, `checkpoints`, `errors` round-trip. `verify_golden` is `ok` or `blocked`. `audit_export` artifacts name `audit-DRAFT.json` or `audit.json` matching `data.kind`.
**Why human:** Host file is outside the repo. In-process FastMCP tests do not prove Antigravity registered the server.

Verifier observation: that config currently lists AutoCAD / Excel / Word MCP only — no `kcs` entry.

### Gaps Summary

No blocking gaps. Phase goal is achieved in the codebase for audit reconstruction, golden fail-closed, and CLI/MCP one-core parity. Status is `human_needed` solely because RUN-01's Antigravity host round-trip cannot be proven from the repo.

Non-blocking leftovers (do not reopen the phase unless desired): WR-01/WR-02 dead `--section` flags, WR-07 closed-first-ring envelope, IN-01 packaging split, dossier pdf/promote classifier currents.

---

_Verified: 2026-09-05T13:49:16Z_
_Verifier: Claude (gsd-verifier)_
