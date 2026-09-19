---
phase: "12"
slug: "reconciliation-and-controlled-outputs"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-17"
---

# Phase 12 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded from `12-RESEARCH.md` § Validation Architecture. Task IDs filled by planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 |
| **Config file** | `pyproject.toml` (`pythonpath = ["src"]`, `--import-mode=importlib`, markers `requires_excel` / `requires_tessdata`) |
| **Quick run command** | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py tests/test_culvert_output.py tests/test_audit.py -q --tb=short` |
| **Full suite command** | `PYTHONUTF8=1 uv run python -m pytest -q --tb=short` |
| **Estimated runtime** | ~120 seconds (full suite; Excel-marked tests skipped unless host is present) |

---

## Sampling Rate

- **After every task commit:** Run `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py tests/test_culvert_output.py tests/test_audit.py -q --tb=short`
- **After every plan wave:** Run `PYTHONUTF8=1 uv run python -m pytest -q --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green **and** `tests/golden/` shows zero phase commits
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

Planner must assign Task IDs / Plan / Wave. Rows below are the Wave-0 contract from RESEARCH.md — every REC/DOC/AUD-ID has an automated command.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 12-W0-01 | 12-01 | 1 | DOC-06 | T-12-01 | Host probe: `oddHeader` + print area + A3 landscape survive `office.export_pdf`; accented PDF text | integration (`requires_excel`) | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -k "host_probe" -x -m requires_excel` | ✅ | ✅ green |
| 12-REC-01 | 12-01 | 1 | REC-01 | T-12-03 | Two sides + difference + status per row; missing side is `None`, never `0` | unit | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py -k "rec01" -x` | ✅ | ✅ green |
| 12-REC-01b | 12-01 | 1 | REC-01 | T-12-03 | Pairing is a proposal; value-proximity never proposed as a match | unit | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py -k "pair_proposal" -x` | ✅ | ✅ green |
| 12-REC-02 | 12-02 | 2 | REC-02 | T-12-03 | Adjustment isolated; measured geometry unchanged; unapproved stays pending | unit | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py -k "adjustment_isolated or group_approve or exclusion_unmatched" -x` | ✅ | ✅ green |
| 12-REC-03 | 12-04 | 4 | REC-03 | T-12-04 | Reference set stays `preparing` until mandatory rows close; `_Chuan` filename is not authority | unit | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_reconcile.py -k "reference or not_filename_authority" -x` | ✅ | ✅ green |
| 12-DOC-04 | 12-05 | 5 | DOC-04 | T-12-01 | Quantity workbook sheets + refuse existing path / `.xlsm` / locked run | unit | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -k "doc04" -x` | ✅ | ✅ green |
| 12-DOC-05 | 12-03 | 3 | DOC-05 | T-12-03 | Purchase workbook from approved basis; missing rule field pending, never 0%/default ROUNDUP | unit | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -k "doc05 or purchase_rule_gate" -x` | ✅ | ✅ green |
| 12-DOC-06 | 12-05 | 5 | DOC-06 | T-12-01 | PDF from output workbook; print area preserved; no `.xlsm` save; source sha256 unchanged | unit + integration | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -k "doc06 or no_xlsm_save or source_unchanged" -x` | ✅ | ✅ green |
| 12-DOC-07 | 12-06 | 6 | DOC-07 | T-12-04 | DRAFT header + `Chưa giải`; OFFICIAL refused while mandatory unresolved; no CLI/MCP bypass; whole-set; two-step | unit + contract | `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py -k "draft or official_gate or whole_set or two_step or no_bypass" -x` | ✅ | ✅ green |
| 12-AUD-03 | 12-06 | 6 | AUD-03 | T-12-02 | Culvert audit `kind: accepted` without `tabular.json`; every row traces; earthwork tests stay green | unit | `PYTHONUTF8=1 uv run python -m pytest tests/test_audit.py -k "culvert_accepted or culvert_trace or culvert_payload" tests/test_golden_gate.py -q` | ✅ (extend) | ✅ green |
| 12-RUN-02 | 12-01 | 1 | RUN-02 | T-12-04 | CLI/MCP parity for every new op; typed tools not dispatcher | contract | `PYTHONUTF8=1 uv run python -m pytest tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher tests/test_kcs_mcp.py -k "parity_culvert" -q` | ✅ (extend) | ✅ green |
| 12-BASE-01 | 12-06 | 6 | BASE-01 | T-12-02 | Golden K95/K98 regression untouched | regression | `PYTHONUTF8=1 uv run python -m pytest tests/test_golden.py tests/test_golden_gate.py tests/test_audit.py tests/test_dossier.py -q` | ✅ | ✅ green |

*Status: ✅ green · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_culvert_reconcile.py` — row model, pairing proposal, adjustment isolation, group approval, reference set (REC-01/02/03); imports of new modules live **inside test bodies** so collection succeeds while the module is RED
- [x] `tests/test_culvert_output.py` — workbook builders, print layout, DRAFT/OFFICIAL gate, whole-set release, no-bypass (DOC-04..07)
- [x] `tests/test_audit.py` — extend with culvert-domain accept + trace tests; keep earthwork tests untouched
- [x] `tests/test_kcs_mcp.py` — extend `INTEGRATE_TOOLS` and add each new op's CLI/MCP parity case
- [x] `tests/test_culvert_takeoff.py` — membership assertion `assert "purchase" in takeoff.RULE_KINDS`
- [x] Host probe (first task, `requires_excel`): one-sheet `.xlsx` with `oddHeader` + print area + A3 landscape, export via `office.export_pdf`, assert PDF text contains the header and a known accented string — decides DRAFT marker mechanism before export code
- [x] Synthetic labelled reference fixture only (no KM122 numbers) for REC-03 tests
- [x] Framework install: none — pytest 9.1.1 and both markers already exist

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Pairing proposals match engineering identity, not just the gate | REC-01 / D-01 | Tests prove identity-keyed pairing and refuse value-proximity; they cannot certify a real BVTC row is the right sibling | Engineer reviews proposed pairs + both locators at the checkpoint |
| Adjustment/conflict decisions are legitimate engineering calls | REC-02 / D-03 | Tests prove isolation and pending; they do not pick KM122 answers | Engineer records basis; unresolved stays visible |
| Closed reference-set expected values | REC-03 / D-13 | CONTEXT: KM122 is development, not golden; `accuracy_not_demonstrated` until engineer closes the set | Do not pin `templates/` or `_Chuan.xlsx` as expected answers; EVAL/hold-out remains Phase 13 |
| Purchase waste / thương phẩm / rounding rules | DOC-05 / D-07 | Example order sheet has no waste/stock/round-up columns; missing stays missing | Engineer reviews proposed rule table + source citation; tests only prove the gate |
| Human sign-off of reconcile groups / reference close / release | DOC-07 / D-15 | Reviewer string is not proof of a person | Live CLI/MCP elicitation on a real run; tests mock confirm and assert `official_provenance` |
| Print layout readable on A3 landscape | DOC-04 / D-12 | Automated PDF text check does not prove column width or type size | Engineer opens the produced PDF; tests keep watermark, appendix, unresolved rows, and print area |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated
---

## Validation Audit 2026-09-19

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

All 8 phase requirement IDs (REC-01, REC-02, REC-03, DOC-04, DOC-05, DOC-06, DOC-07, AUD-03)
plus RUN-02 and BASE-01 are COVERED — every automated command in the Per-Task Map was
re-run against HEAD (688e7a8..c2b5087 range, post 12-10) and returned green. No MISSING or
PARTIAL rows; no auditor dispatch was required. Full suite: 522 passed.
