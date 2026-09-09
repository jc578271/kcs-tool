---
phase: "8"
slug: "carryover-gates-and-agy-tracer"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-09"
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1 (installed; src layout, `--import-mode=importlib`, `pythonpath=["src"]`) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (existing — no Wave 0 install needed) |
| **Quick run command** | `.venv/Scripts/python.exe -m pytest tests/test_pdf_calibration.py tests/test_area.py -x -q` |
| **Full suite command** | `uv run pytest` (PYTHONUTF8=1 per project convention) |
| **Estimated runtime** | ~20 s quick / ~90 s full (340+ tests, unit-level, no host required) |

---

## Sampling Rate

- **After every task commit:** the task's own `<automated>` verify (named tests) + the quick run command when it touched `src/kcs_core/`
- **After every plan wave:** `uv run pytest` (full suite) — mandatory, all five plans
- **Before `/gsd-verify-work`:** Full suite green + `git log --oneline <baseline>..HEAD -- tests/golden/` empty (fixtures byte-identical all phase)
- **Max feedback latency:** ~90 seconds (full suite); named-test verifies return in <20 s

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 8-01-01 | 01 | 1 | BASE-01 | T-08-05 | Baseline recorded honestly; red baseline stops, never edits tests away | evidence + full suite | `uv run pytest -q` + evidence grep | ✅ | ⬜ pending |
| 8-01-02 (tracer) | 01 | 1 | PDF-01, BASE-01 | T-08-07 | Degenerate calibration (zero page delta / "None" scale) fails closed at propose time; nothing persisted | unit + in-memory MCP | `uv run pytest tests/test_pdf_calibration.py::test_fail_closed_same_y_v_anchors tests/test_kcs_mcp.py::test_calibration_propose_same_y_v_anchors_error_envelope -q` | ✅ | ⬜ pending |
| 8-02-01 | 02 | 2 | PDF-01 | — | Calibration gate row cannot shadow geometry tokens; lobe component_id survives | unit (RED-first) | `uv run pytest tests/test_area.py -q` (incl. `test_calibration_row_does_not_shadow_geometry_token`, `test_k_region_keeps_lobe_component_id`) | ✅ | ⬜ pending |
| 8-02-02 | 02 | 2 | PDF-01 | T-08-02 | Unrecorded source refused at every pdfimg entry point; PDF tokens carry current row-level provenance; overlays named by section | unit (RED-first) | `uv run pytest tests/test_pdf_ingest.py tests/test_pdf_geometry.py -q` (incl. `test_unrecorded_source_refused`, `test_pdf_token_provenance_current`, `test_edit_overlay_named_by_section`, `test_edit_recomputes_lobe_candidates`) | ✅ | ⬜ pending |
| 8-02-03 | 02 | 2 | PDF-01 | T-08-03, T-08-08 | `--section` traversal refused; geometry approve never signs stale state (live-preview-first) | unit (RED-first) | `uv run pytest tests/test_ops.py tests/test_geometry.py tests/test_audit.py -q` (incl. `test_geometry_propose_resolves_bare_section`, `test_geometry_approve_refuses_traversal_section`, `test_geometry_approve_prefers_live_lobe_preview`) | ✅ | ⬜ pending |
| 8-03-01 | 03 | 3 | MAP-07 | T-08-SC | No pydantic declaration before blocking-human legitimacy decision | checkpoint:human-verify | human gate (blocking-human) — resume signal recorded | ✅ | ⬜ pending |
| 8-03-02 | 03 | 3 | MAP-07 | T-08-01 | `human_confirmed=true` impossible without host-mediated elicitation accept (ValueError at core) | unit (RED-first) | `uv run pytest tests/test_profile.py::test_human_evidence_refuses_unbacked_confirmation tests/test_ops.py::test_official_token_provenance -q` | ✅ | ⬜ pending |
| 8-03-03 | 03 | 3 | MAP-07 | T-08-01, T-08-05 | Rejections are content-bound ledger rows; locked runs never emit pending lists; probe records observations only | unit (RED-first) | `uv run pytest tests/test_ops.py::test_pdf_reject_records_decision tests/test_ops.py::test_op_pending_lists_awaiting_gates tests/test_ops.py::test_op_pending_locked_run_reports_lock tests/test_ops.py::test_op_host_probe_writes_artifact tests/test_cli.py -q` | ✅ | ⬜ pending |
| 8-04-01 | 04 | 4 | AGY-01, MAP-07 | T-08-06 | In-memory elicitation failure records honestly inside the envelope (no traceback); live stdio transport exposes all tools | unit + script | `uv run pytest tests/test_kcs_mcp.py::test_host_probe_envelope_fail_closed -q` + `uv run python scripts/mcp_stdio_smoke.py` (asserts host_probe/pdf_reject/pending in live tools/list) | ✅ (script created in-task) | ⬜ pending |
| 8-04-02 | 04 | 4 | AGY-01, MAP-07 | T-08-01, T-08-04 | Real host session; Ask-mode human pause preserved (no mcp(kcs/*) pre-approval); probe outcome recorded verbatim | checkpoint:human-action | human gate (blocking-human) — host evidence verified via run-dir host_probe.json + screenshots | n/a (session) | ⬜ pending |
| 8-04-03 | 04 | 4 | AGY-01, MAP-07 | T-08-06 | Host evidence separated from local smoke; every reference hashed and re-computable | evidence + script | record-file greps per plan `<automated>` + sha256 re-computation | ✅ | ⬜ pending |
| 8-05-01 | 05 | 5 | UAT-01 | T-08-02 | Historical leads identity-checked (content, not filename) before any sign-off use; sources untouched | evidence + script | prep-file greps per plan `<automated>` (4× sha256 + verdicts) | ✅ | ⬜ pending |
| 8-05-02 | 05 | 5 | UAT-01, MAP-07 | T-08-01, T-08-02 | Sign-off bound to displayed content hashes; source before==after; human_needed is a valid honest end | checkpoint:human-action | human gate (blocking-human) — approvals.json rows + hash equality verified in Task 3 | n/a (session) | ⬜ pending |
| 8-05-03 | 05 | 5 | UAT-01, BASE-01 | T-08-01, T-08-02, T-08-06 | Final suite green with golden fixtures byte-identical all phase; exactly one honest UAT verdict, no fabricated reviewer | full suite + evidence | `uv run pytest -q` + `git log --oneline <baseline-sha>..HEAD -- tests/golden/ \| wc -l` == 0 + outcome-file greps | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements: pytest 9.1.1 configured in `pyproject.toml`, all target test files exist (`tests/test_pdf_calibration.py`, `test_area.py`, `test_pdf_ingest.py`, `test_pdf_geometry.py`, `test_ops.py`, `test_geometry.py`, `test_audit.py`, `test_profile.py`, `test_cli.py`, `test_kcs_mcp.py`). No framework install, no conftest additions. New named tests are written **test-first inside their implementation task** (RED observed before the fix) — that is this phase's Wave 0 equivalent; `wave_0_complete: true` reflects that no separate prerequisite plan is needed.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live AGY host session: /mcp connection, tool discovery, Ask-mode permission cards, Vietnamese request → checkpoint stop, elicitation observation | AGY-01, MAP-07 | D-11: only host-originated evidence counts; no test harness can substitute for the real Antigravity host | Follow `evidence/AGY-session-checklist.md` (08-04 Task 2); capture screenshots + host_probe.json; resume signal records live tool count + elicitation outcome |
| pydantic package-legitimacy decision | MAP-07 | T-08-SC gate: declaring a [SUS]-flagged direct dependency requires a human | 08-03 Task 1: verify pypi.org/project/pydantic + installed 2.13.x; approve/reject (reject → A5 no-elicitation fallback) |
| D-16 UAT engineer sign-off on Km30+660 bound to displayed content | UAT-01, MAP-07 | Business approval is a human decision (D-01/D-02); auto-run output can never be sign-off | Follow `evidence/UAT-D16-prep.md` (08-05 Task 2); approvals via content-hash tokens; verdict = signed-off or human_needed with the gap named |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies (checkpoint tasks carry blocking-human gates + post-hoc artifact/hash checks in the following auto task)
- [x] Sampling continuity: no 3 consecutive tasks without automated verify (each checkpoint is immediately followed by an auto task with automated verification of its artifacts)
- [x] Wave 0 covers all MISSING references (none — see Wave 0 section)
- [x] No watch-mode flags (all pytest runs one-shot `-q`; no `-x` in full-suite verifies)
- [x] Feedback latency < 90 s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
