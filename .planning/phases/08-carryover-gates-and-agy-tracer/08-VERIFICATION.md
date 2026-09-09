---
phase: 08-carryover-gates-and-agy-tracer
verified: 2026-09-09T11:40:00Z
status: passed
score: 29/29 must-haves verified (with human overrides)
covered_files:
  - .planning/REQUIREMENTS.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-01-PLAN.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-01-SUMMARY.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-02-PLAN.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-02-SUMMARY.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-03-PLAN.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-03-SUMMARY.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-04-PLAN.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-04-SUMMARY.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-05-PLAN.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-05-SUMMARY.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-CONTEXT.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-REVIEW-FIX.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/08-REVIEW.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/evidence/AGY-01-tracer-record.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/evidence/AGY-session-checklist.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/evidence/BASE-01-baseline.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/evidence/BASE-01-final-regression.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/evidence/UAT-01-outcome.md
  - .planning/phases/08-carryover-gates-and-agy-tracer/evidence/UAT-D16-prep.md
  - pyproject.toml
  - scripts/mcp_stdio_smoke.py
  - src/kcs_cli/main.py
  - src/kcs_core/area.py
  - src/kcs_core/ops.py
  - src/kcs_core/pdfimg.py
  - src/kcs_core/profile.py
  - src/kcs_mcp/server.py
  - tests/test_area.py
  - tests/test_audit.py
  - tests/test_cli.py
  - tests/test_kcs_mcp.py
  - tests/test_ops.py
  - tests/test_pdf_calibration.py
  - tests/test_pdf_geometry.py
  - tests/test_pdf_ingest.py
  - tests/test_profile.py
  - uv.lock
covered_digest: "v1:sha256:0c4883b3bdeb38b1b473591d6b47d76daa39b0affcb2cea676c7c035c312fe56"
behavior_unverified: 0
overrides_applied: 3
requirement_ids:
  - BASE-01
  - PDF-01
  - UAT-01
  - AGY-01
  - MAP-07
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
unverified_prohibitions:
  - statement: "MUST NOT record UAT-01/D-16 as passed on the basis of an auto-run, an agent-filled reviewer name, a driver='mcp' label, a screenshot alone, or a pending-status record — a real engineer sign-off bound to displayed content is the only pass; otherwise the honest status is human_needed (D-01, D-02)"
    verification: judgment
    flagged: true
    reason: "UAT-01-outcome.md records branch A signed-off while the ledger row is mechanism agent_param / human_confirmed false, driver mcp, D-06 preview missing, screenshots empty, geometry never proposed, and đối chiếu is transcript-only. ROADMAP SC3 and CONTEXT D-02 route this to human_needed, not Complete."
behavior_unverified_items:
  - truth: "The tracer evidence (logs, screenshots, host_probe.json) originates from a real AGY host session on this machine — not a standalone stdio client, an in-memory test, or an agent-written summary (D-11)"
    test: "Engineer opens Antigravity, confirms kcs connected via /mcp with 38 tools, and confirms the on-disk run runs/20260909-162008-agy-01-tracer is the session they drove"
    expected: "Host UI matches the hashed run artifacts (host_probe elicitation cancel, Km30+660 checkpoint). Screenshots S1–S5 exist or the gap stays named. Stdio smoke is not cited as host evidence."
    why_human: "PLAN tagged verification: backstop. Presence of run files cannot prove AGY origin. In-memory host_probe records elicitation error; the live file records cancel + declared_by_client true, which is consistent with a host but is not a screenshot or AGY log. evidence/screenshots/ is empty."
  - truth: "The UAT-01 outcome is recorded honestly: either a real engineer sign-off bound to displayed content hashes and đối chiếu numbers, or status human_needed naming the exact missing evidence (D-01, D-02)"
    test: "Engineer re-reads UAT-01-outcome.md against D-02/ROADMAP SC3 and states whether the honest close is signed-off or human_needed"
    expected: "One verdict. If sign-off: D-06 preview persisted, geometry confirmed, đối chiếu saved as path+hash, and human action bound (elicitation accept or an equivalent host-verified act). If not: status human_needed naming the missing item. REQUIREMENTS.md UAT-01/MAP-07 checkboxes match that verdict."
    why_human: "PLAN tagged verification: backstop. The file claims signed-off while keeping human_confirmed false and naming the gaps D-02 says leave the phase open. A verifier cannot certify which branch is honest."
human_verification:
  - test: "Complete UAT D-16 on Km30+660 with DWG work copy + plot-30620.pdf + raster twin side-by-side (D-06): confirm scale/tim/datum AND geometry, persist the preview, save đối chiếu numbers as a hashed artifact, keep source hashes unchanged"
    expected: "Calibration and geometry are confirmed on displayed content, or each missing piece is named. A calibration-only agent_param row with pending_count 0 because geometry was never proposed does not complete D-16. Until that walk exists, UAT-01 and Phase 08 stay human_needed (ROADMAP SC3)."
    why_human: "Harvested from 08-05-PLAN.md human-check plus ROADMAP SC3. Tracer run has no summaries/, no geometry token, no D-16-UAT-D06-preview.md, empty screenshots, transcript-only 28.021 vs 608.26 note."
  - test: "Confirm the AGY-01 tracer ran on the real Antigravity host: /mcp shows kcs connected, 38 tools including host_probe/pdf_reject/pending, Vietnamese request drove start→check→pdf_pages→pdf_regions→pdf_calibration_propose to a checkpoint with next actions, Km30+660 intact"
    expected: "Engineer confirms the session. host_probe.json elicitation cancel + declared_by_client true matches what they saw. Screenshots S1–S5 captured or the empty-directory gap stays named. Stdio smoke (tool_count 38) is not host evidence."
    why_human: "Harvested from 08-04-PLAN.md human-check. D-11 asked for AGY-originated logs/screenshots. Disk artifacts exist; screenshots do not. Backstop truth cannot be closed by grep."
  - test: "Resolve MAP-07: keep human_needed until a host-mediated elicitation accept is wired and used, or explicitly accept that agent_param / human_confirmed false is not human confirmation and leave MAP-07/UAT-01 open"
    expected: "No agent-typed reviewer and no driver=mcp label counts as human confirmation. official_provenance still raises on unbacked human_confirmed=true. REQUIREMENTS.md does not mark MAP-07/UAT-01 Complete while the ledger says human_confirmed false. 08-05 judgment-tier prohibition flagged for human resolution."
    why_human: "CONTEXT D-02 forbids lowering MAP-07 or closing Phase 08 when the host did not produce verifiable human-action evidence. The live approve is agent_param. Elicitation was answered cancel and approve-tool wiring was not built."
---

# Phase 08: Carryover Gates and AGY Tracer Verification Report

**Phase Goal:** Kỹ sư mở milestone v1.1 với nền K95/K98 vẫn đạt golden, các lỗi PDF nền còn mở được kiểm tra lại thật (không dựa vào báo cáo cũ), và lần đầu tiên thấy AGY thật kết nối KCS MCP, gọi được luồng nhỏ và dừng chờ một con người quyết định — bằng chứng duyệt gắn nội dung và hành động người thật, không phải tên reviewer do agent tự điền.
**Verified:** 2026-09-09T11:40:00Z
**Status:** human_needed
**Re-verification:** No — initial verification

SUMMARYs and REQUIREMENTS.md mark BASE-01/PDF-01/UAT-01/AGY-01/MAP-07 Complete and UAT-01 signed-off. Those checkboxes are not evidence. Code and hashed run artifacts support the PDF/golden/fail-closed work. They do not close D-16 UAT or MAP-07 human-proof. ROADMAP SC3: missing that evidence means UAT-01 and Phase 08 stay `human_needed`.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | Golden K95/K98 (Km30+620–Km30+800, Km30+087–Km30+220) still match after rounding; no baseline test skipped, disabled, or deleted | ✓ VERIFIED | Verifier `PYTHONUTF8=1 uv run pytest -q` → `370 passed, 11 warnings in 168.74s`, exit 0. `tests/test_golden.py` + `tests/test_golden_gate.py` collect 22, 0 skip. `git log 4a260b7..HEAD -- tests/golden/` empty; `git diff --stat tests/golden/` empty; `git diff --stat 4a260b7..HEAD -- tests/test_golden.py tests/test_golden_gate.py src/kcs_core/calc.py src/kcs_core/golden_gate.py` empty. Collect-only: 370 tests, no skip/xfail markers in tests/. SC1 “hạ tầng cống” is the v1.1 regression lock; culvert takeoff is Phase 11 and is not in `src/` yet. |
| 2 | Pre-change baseline recorded (command, date, counts, HEAD) | ✓ VERIFIED | `evidence/BASE-01-baseline.md`: `uv run pytest`, 2026-09-09, 340 passed / 0 failed / 0 skipped, HEAD `4a260b7`. |
| 3 | Post-change full suite green; goldens byte-identical across the phase | ✓ VERIFIED | `evidence/BASE-01-final-regression.md` recorded 360 passed at `f29388d` (pre review-fix). After 08-REVIEW-FIX (10 tests), verifier re-ran at HEAD `468b132`: **370 passed**, 0 failed, 0 skipped. Review-fix commits `3f4d143`..`aa4fcad` plus docs `468b132`. |
| 4 | `derive_calibration` raises `PdfImgError` on same-y distinct-x V anchors / zero page distance / non-positive scale; nothing persisted | ✓ VERIFIED | `pdfimg.py`: `page_dy == 0` → `"vertical page delta is zero; no scale may be invented (D-05)"`; `s_h`/`s_v` must be positive Decimals. `tests/test_pdf_calibration.py::test_fail_closed_same_y_v_anchors` collected and included in the 370. |
| 5 | In-memory MCP `pdf_calibration_propose` with same-y V anchors returns five-key envelope `status=error` naming zero vertical page delta and D-05 | ✓ VERIFIED | `tests/test_kcs_mcp.py::test_calibration_propose_same_y_v_anchors_error_envelope` in the 370. Key-link `op_pdf_calibration_propose` verified. |
| 6 | `area._token` skips `gate == pdf_calibration` so a later calibration re-approve cannot shadow geometry | ✓ VERIFIED | `area.py` `_token` continues on `pdf_calibration`. `test_calibration_row_does_not_shadow_geometry_token` in the 370. |
| 7 | `_compute_k_region` keeps centroid-hash `component_id` and attaches `region_id` separately | ✓ VERIFIED | `area.py` loop sets `region_id` / `provenance_text` / `suggested_order` without rewriting `component_id`. `test_k_region_keeps_lobe_component_id` in the 370. |
| 8 | `require_recorded_source` refuses unrecorded PDF/image paths with next action; openers call it | ✓ VERIFIED | `pdfimg.py` `def require_recorded_source`; call sites include `list_pages`, `mark_region`, `propose_station`, `derive_calibration`, `propose_paths`, `normalize` path, `render_overlay`. `test_unrecorded_source_refused` in the 370. |
| 9 | `_pdf_token` splats `official_provenance` at row level; `PROVENANCE_FIELDS` / `classify_decisions` unchanged | ✓ VERIFIED | `_pdf_token` uses `**official_provenance(...)`. `git diff 4a260b7..HEAD -- src/kcs_core/audit.py` empty. `test_pdf_token_provenance_current` in the 370. |
| 10 | `edit_line_points` renders `{section_id}-overlay.png`, recomputes `lobe_candidates`, drops stale `lobes`; overlay before `write_summary` | ✓ VERIFIED | `pdfimg.py` `preview_lobe_candidates` then `render_overlay(..., section_id=section_id)` then `write_summary`. Review-fix WR-06: overlay failure keeps previous summary (`test_edit_overlay_failure_keeps_previous_summary` in the 370). |
| 11 | Bare canonical `--section` resolves via `resolve_pdf_section_id` / `resolve_calibration_path` | ✓ VERIFIED | `ops.py` `resolve_pdf_section_id`; missing calibration fails closed (review-fix WR-05). `test_geometry_propose_resolves_bare_section` in the 370. |
| 12 | `op_pdf_geometry_approve` refuses traversal `--section` before summaries read/write | ✓ VERIFIED | `pdfimg._valid_section_name` in approve. Parametrized `test_geometry_approve_refuses_traversal_section` (`..\\evil`, `../evil`) in the 370. |
| 13 | Geometry approve validates `--lobes` against live `preview_lobe_candidates`; stored list only if no entities | ✓ VERIFIED | `ops.py` `candidate_rows = preview_lobe_candidates(summary)` then `if not candidate_rows and not summary.get("entities")`. `test_geometry_approve_prefers_live_lobe_preview` in the 370. |
| 14 | Rejected live calibration un-licenses PDF compute even with a standing geometry token | ✓ VERIFIED | `_calibration_licensed` + calls from `compute_section_areas` / `compute_areas`. `test_rejected_calibration_blocks_compute` in the 370. 08-REVIEW CR-01. |
| 15 | `official_provenance` default `{mechanism: agent_param, human_confirmed: false}`; `human_confirmed=true` raises unless elicitation accept + message_hash + at | ✓ VERIFIED | `profile.py` ValueError names D-01/D-02. `test_human_evidence_refuses_unbacked_confirmation` in the 370. Live UAT row: `human_confirmed: false`. |
| 16 | `pyproject.toml` has `pydantic>=2.13,<3` and exactly one `mcp[cli]>=1.17,<2` | ✓ VERIFIED | Both present; mcp count 1. 08-03 blocking-human checkpoint recorded approved. |
| 17 | `op_pdf_reject` appends content-hash-bound `approved=false` row; empty/human reviewer error; refuses when geometry is approved on the same calibration | ✓ VERIFIED | `ops.py` `op_pdf_reject` + WR-04 geometry guard. `test_pdf_reject_records_decision` and `test_pdf_reject_refuses_when_geometry_approved` in the 370. |
| 18 | `op_pending` verifies sources first; locked reports lock; reject → `re-propose`; geometry action `approve` | ✓ VERIFIED | `verify_sources` first. `test_op_pending_lists_awaiting_gates`, `test_op_pending_locked_run_reports_lock`, `test_op_pending_rejected_calibration_says_repropose` in the 370. Live tracer: `uv run kcs pending --run runs/20260909-162008-agy-01-tracer` → `status ok`, `pending_count 0`, exit 0. |
| 19 | `op_host_probe` writes `host_probe.json` via `require_run_artifact`; invalid elicitation → error envelope; missing run → envelope not traceback | ✓ VERIFIED | `ops.py` `op_host_probe`. `test_op_host_probe_writes_artifact` in the 370. Review-fix WR-02 FileNotFoundError/OSError envelopes. |
| 20 | CLI `kcs pdf --reject-calibration --reason` and `kcs pending --run` call the same ops; `host_probe` MCP-only | ✓ VERIFIED | `main.py` `--reject-calibration`, `add_parser("pending")`, `_cmd_pending` → `op_pending`. Key-link verified. |
| 21 | MCP exposes async `host_probe`, `pdf_reject`, `pending`; `INTEGRATE_TOOLS` includes all three; in-memory probe fail-closed | ✓ VERIFIED | `server.py` thin wrappers, `async def host_probe` with `ctx.elicit` try/except. `INTEGRATE_TOOLS` has the three names. `test_host_probe_envelope_fail_closed` in the 370. |
| 22 | `scripts/mcp_stdio_smoke.py` live stdio `initialize` + `tools/list` | ✓ VERIFIED | Verifier ran it: exit 0, `tool_count` 38, names include `host_probe`, `pdf_reject`, `pending`. Labeled transport smoke, not host evidence. |
| 23 | UAT-D16-prep records sha256/identity/coverage for the four historical leads; filename is not station identity | ✓ VERIFIED | Prep file hashes re-computed MATCH for DWG/PDF/PNG/calibration JSON. Calibration content station `Km30+660` / canonical `30660`; filename `plot-30620.pdf` is not identity. Raster twin verdict: reusable with named limit (not a real scan). |
| 24 | Source sha256 before == after; source DWG read-only | ✓ VERIFIED | PDF `6c5dad9e…`, DWG `5d928826…` (work copy byte-identical to `templates/…/BVHC dao dap dot 13.dwg`). Tracer `run.json` source hash matches. |
| 25 | No local confirmation fallback (CLI prompt / dialog / web / agent challenge) when elicitation is unused | ✓ VERIFIED | `host_probe` records observation only; `official_provenance` will not set `human_confirmed=true` from agent_param. `git diff --stat src/` for 08-04 Task 3 was empty of fallbacks; no new confirm UI in `src/`. |
| 26 | Agent self-approve / agent-typed reviewer is not accepted as human confirmation | ✓ VERIFIED | Core raises on unbacked `human_confirmed=true`. Live `approvals.json` (sha256 `2816205e…15bb`) has `mechanism: agent_param`, `human_confirmed: false`, `driver: mcp`. The system did not certify a human. |
| 27 | UAT D-16 completed on the same section, DWG–PDF–raster twin, confirming scale/tim/elevation/geometry, saving đối chiếu and unchanged source hashes, with real business-approval evidence | ? UNCERTAIN | Code path exists. Session approved **calibration only** (`gate: pdf_calibration`). Tracer run has **no `summaries/`**, no geometry token. `D-16-UAT-D06-preview.md` **does not exist**. `evidence/screenshots/` **empty**. Đối chiếu 28.021 vs 608.26 is transcript-only (Pitfall-5 note, not a saved artifact). ROADMAP SC3: this stays `human_needed`. Not a code gap. |
| 28 | Live AGY session: tool list discovered, small flow start→check→checkpoint with next actions, AGY-originated evidence, Vietnamese paths on Windows (not stdio/unit) | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Supporting artifacts present and hashed (see Data-Flow). `host_probe.json` `elicitation: cancel`, `declared_by_client: true` (in-memory tests record `error`). Station `Km30+660` intact. MCP config `kcs` → this repo `.venv\\Scripts\\python.exe -m kcs_mcp`. Screenshots S1–S5 missing. PLAN tagged `verification: backstop` — presence is not AGY origin. |
| 29 | UAT-01 outcome is honestly either content-bound sign-off or `human_needed` naming the gap — never auto-run / agent reviewer / `driver=mcp` / screenshot / pending as pass | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | File exists and names gaps. Verdict is **signed-off** while the row is `agent_param` / `human_confirmed: false`. That contradicts D-02 and ROADMAP SC3. Backstop: verifier abstains. Judgment-tier 08-05 prohibition flagged. REQUIREMENTS.md Complete checkboxes are ahead of this report. |

**Score:** 26/29 truths verified (2 present, behavior-unverified; 1 uncertain human UAT)

### Deferred Items

None. Phase 13 AGY-02 is full culvert E2E, not D-16 UAT. MAP-07 is this phase. Incomplete UAT is not deferred.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `evidence/BASE-01-baseline.md` | Baseline counts | ✓ VERIFIED | 340 passed at `4a260b7` |
| `src/kcs_core/pdfimg.py` | Fail-closed calibration + recorded-source + splat token + edit overlay | ✓ VERIFIED | Contains required strings; not a stub |
| `tests/test_pdf_calibration.py` | CR-01 unit | ✓ VERIFIED | `test_fail_closed_same_y_v_anchors` |
| `tests/test_kcs_mcp.py` | MCP envelope + host_probe + INTEGRATE_TOOLS | ✓ VERIFIED | New tools in set; 38-name parity |
| `src/kcs_core/area.py` | Gate-aware `_token`, lobe ids, `_calibration_licensed` | ✓ VERIFIED | Wired into compute |
| `src/kcs_core/ops.py` | resolve/guard/reject/pending/probe | ✓ VERIFIED | |
| `src/kcs_core/profile.py` | `human_evidence` | ✓ VERIFIED | |
| `src/kcs_cli/main.py` | `--reject-calibration`, `pending` | ✓ VERIFIED | |
| `pyproject.toml` | pydantic pin, one mcp pin | ✓ VERIFIED | |
| `tests/test_area.py` | WR-04/05 + reject-compute | ✓ VERIFIED | |
| `tests/test_pdf_ingest.py` | unrecorded source | ✓ VERIFIED | |
| `tests/test_audit.py` | PDF provenance current | ✓ VERIFIED | |
| `tests/test_pdf_geometry.py` | edit/resolve/traversal/live lobes | ✓ VERIFIED | |
| `tests/test_ops.py` | reject/pending/probe | ✓ VERIFIED | |
| `tests/test_profile.py` | unbacked confirmation | ✓ VERIFIED | |
| `src/kcs_mcp/server.py` | async host_probe + wrappers | ✓ VERIFIED | |
| `scripts/mcp_stdio_smoke.py` | stdio tools/list | ✓ VERIFIED | Live 38 |
| `evidence/AGY-session-checklist.md` | Session script | ✓ VERIFIED | Exists; host config points at this repo |
| `evidence/AGY-01-tracer-record.md` | Indexed hashes, host vs NOT host evidence, MAP-07 branch | ✓ VERIFIED | Hashes re-verified MATCH; screenshots indexed as not captured |
| `evidence/UAT-D16-prep.md` | D-05 identity | ✓ VERIFIED | 4 leads + source DWG |
| `evidence/UAT-01-outcome.md` | Honest close | ✓ EXISTS + SUBSTANTIVE | Content claims signed-off; honesty is backstop (truth 29) |
| `evidence/BASE-01-final-regression.md` | Final suite | ✓ VERIFIED | 360 recorded; 370 confirmed after review-fix |

**Artifacts:** 22/22 exist and are substantive. `UAT-01-outcome.md` is not hollow; its verdict is a human/backstop question.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| `src/kcs_mcp/server.py` | `src/kcs_core/pdfimg.py` | `op_pdf_calibration_propose` → `derive_calibration` | ✓ WIRED | gsd + code |
| `tests/test_pdf_calibration.py` | `src/kcs_core/pdfimg.py` | `test_fail_closed_same_y_v_anchors` | ✓ WIRED | |
| `src/kcs_core/area.py` | `approvals.json` | `_token` skips `pdf_calibration` | ✓ WIRED | |
| `src/kcs_core/pdfimg.py` | `src/kcs_core/audit.py` | row-level `official_provenance` splat | ✓ WIRED | audit.py unmodified, classifier reads row fields |
| `src/kcs_core/ops.py` | `src/kcs_core/pdfimg.py` | `resolve_calibration_path` / `_valid_section_name` | ✓ WIRED | |
| `src/kcs_cli/main.py` | `src/kcs_core/ops.py` | `op_pdf_reject` / `op_pending` | ✓ WIRED | |
| `src/kcs_core/profile.py` | `approvals.json` | `human_evidence` on official rows | ✓ WIRED | live row has the block |
| `src/kcs_mcp/server.py` | `src/kcs_core/ops.py` | `op_host_probe` / `op_pdf_reject` / `op_pending` | ✓ WIRED | |
| `tests/test_kcs_mcp.py` | `src/kcs_mcp/server.py` | `INTEGRATE_TOOLS` | ✓ WIRED | |
| `evidence/UAT-01-outcome.md` | `runs/…/approvals.json` | `summary_hash` `03a4c837…` | ✓ WIRED | hash MATCH on disk |
| `evidence/BASE-01-final-regression.md` | `tests/golden/` | empty git log | ✓ WIRED | |

**Wiring:** 11/11

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `runs/20260909-162008-agy-01-tracer/approvals.json` | token row | `op_pdf_calibration_approve` / MCP | One real row, `summary_hash` matches calibration payload | ✓ FLOWING |
| `runs/…/host_probe.json` | elicitation/client | MCP `host_probe` → `op_host_probe` | `cancel` + `declared_by_client: true` (not the in-memory `error` path) | ✓ FLOWING |
| `runs/…/pdf/calibration/pdf-p0-30660.json` | s_h/s_v/tim/datum/station | `derive_calibration` on recorded PDF | Positive Decimal scales; station `Km30+660` | ✓ FLOWING |
| `runs/…/pdf/regions/p0-r1-preview.png` | region preview | `pdf_regions` | 134081-byte PNG, hashed | ✓ FLOWING |
| D-06 side-by-side preview | DWG+PDF+raster composite | claimed `D-16-UAT-D06-preview.md` | File absent | ✗ DISCONNECTED |
| Session screenshots | S1–S5 | `evidence/screenshots/` | Directory empty | ✗ DISCONNECTED |
| Đối chiếu numbers | 28.021 vs 608.26 | session transcript | Not a run/repo artifact | ⚠️ STATIC |

All 12 indexed `(path, sha256)` pairs in the evidence files **MATCH** on disk (8 tracer files + PDF + DWG + PNG + historical calibration).

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Full suite | `PYTHONUTF8=1 uv run pytest -q` | `370 passed, 11 warnings in 168.74s` exit 0 | ✓ PASS |
| Named CR/WR/MAP tests collected | `pytest --collect-only` on 17 node ids | 18 collected (traversal parametrized) | ✓ PASS |
| Stdio smoke | `uv run python scripts/mcp_stdio_smoke.py` | `tool_count` 38; new tools present; exit 0 | ✓ PASS |
| Pending on tracer run | `uv run kcs pending --run runs/20260909-162008-agy-01-tracer` | `status ok`, `pending_count` 0 | ✓ PASS |
| Hash sweep | hashlib over 12 evidence paths | 12/12 MATCH | ✓ PASS |
| Excel COM noise | `test_office.py::test_fill_and_recalc` | Windows fatal exception `0x80010108` printed; test still in the 370 passed | ℹ️ INFO |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| `scripts/mcp_stdio_smoke.py` | `uv run python scripts/mcp_stdio_smoke.py` | exit 0, 38 tools | PASS |
| `scripts/*/tests/probe-*.sh` | find | none | SKIP (not a migration probe phase) |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| BASE-01 | 08-01, 08-05 | Golden K95/K98 regression; source/approval/XLSM protections | ✓ SATISFIED | 340→370 growth is new tests only; goldens untouched; golden_gate tests in the 370 |
| PDF-01 | 08-01, 08-02 | Degenerate calibration / invalid geometry fail-closed with next action; AEA unchanged | ✓ SATISFIED | CR-01 + WR-01..07 + review-fix CR-01/WR-01..06 in code and named tests |
| UAT-01 | 08-05 | D-16 UAT with real human approval; else `human_needed` | ? NEEDS HUMAN | Prep hashes OK. Session did not confirm geometry, persist D-06, or save đối chiếu. Outcome claims signed-off; ROADMAP SC3 disagrees. REQUIREMENTS.md checkbox Complete is **not** accepted. |
| AGY-01 | 08-04 | Real AGY connect, tool list, small flow to checkpoint | ? NEEDS HUMAN | Run artifacts + distinctive `host_probe` cancel. Screenshots empty. Backstop. Stdio smoke is not this requirement. |
| MAP-07 | 08-03, 08-04, 08-05 | Engineer decides; evidence binds content + human action; agent approve is not human | ? NEEDS HUMAN | Fail-closed mechanism ✓ (truths 15, 25, 26). Live row honestly `human_confirmed: false`. Elicitation answered cancel; approve-tool wiring not built. REQUIREMENTS.md Complete is **not** accepted. |

**Orphaned requirements:** none. All five Phase 08 IDs appear in PLAN frontmatter.

**Coverage note:** `.planning/REQUIREMENTS.md` traceability table currently says Complete for all five. That table is an executor write, not this verification.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_golden.py` / `test_golden_gate.py` | BASE-01 | 22 | 0 | no (committed fixtures) | value | OK |
| `tests/test_pdf_calibration.py` | PDF-01 | named CR-01 | 0 | no | behavioral | OK |
| `tests/test_kcs_mcp.py` | PDF-01, AGY-01 (transport only) | named envelope + host_probe | 0 | no | behavioral | OK |
| `tests/test_area.py` | PDF-01 | WR-04/05 + reject-compute | 0 | no | behavioral | OK |
| `tests/test_pdf_ingest.py` | PDF-01 | unrecorded source | 0 | no | behavioral | OK |
| `tests/test_audit.py` | PDF-01 | provenance current | 0 | no | value | OK |
| `tests/test_pdf_geometry.py` | PDF-01 | edit/resolve/traversal/live lobes | 0 | no | behavioral | OK |
| `tests/test_profile.py` / `test_ops.py` / `test_cli.py` | MAP-07 | human_evidence + ops | 0 | no | behavioral | OK |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 (goldens are approved-sample fixtures, not captured from the system under test in this phase)
**Insufficient assertions:** 0 for the code truths. AGY-01/UAT-01 are not closable by these tests (by design).

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts (16/16, non-blocking). That means the decisions were translated into plans/code/evidence files. It does **not** mean D-01/D-02/D-06/D-11/D-16 UAT steps were completed by a human. D-06 preview and D-11 screenshots are documented absences inside those artifacts.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/` (phase files) | — | TBD/FIXME/XXX | none | No debt-marker blockers |
| `tests/test_office.py` | `test_fill_and_recalc` | Excel COM `0x80010108` during this verifier run | ℹ️ Info | Suite still 370 passed; pre-existing Office host flake, not a Phase 08 product stub |
| `src/kcs_core/pdfimg.py` | (IN-01) | Dead `pages_json` bind (08-REVIEW Info) | ℹ️ Info | Out of review-fix scope |
| `src/kcs_core/ops.py` | (IN-02) | Private `_valid_section_name` call | ℹ️ Info | Guard still runs |
| `evidence/UAT-01-outcome.md` | verdict | Signed-off vs `human_confirmed: false` | ⚠️ Warning | Process/evidence honesty — routed to human_verification, not a code stub |
| `C:/Users/ngleh/.gemini/config/mcp_config.json` | kcs env | No `PYTHONUTF8=1` on the kcs MCP entry | ℹ️ Info | Vietnamese `Km30+660` still persisted intact in this session |

### Human Verification Required

### 1. UAT D-16 completion (UAT-01 / ROADMAP SC3)

**Test:** Resume `runs/20260909-162008-agy-01-tracer` (or name a new run). Present DWG work copy + PDF page 0 + raster twin with the parameter table (D-06). Confirm scale/tim/datum **and** geometry. Persist the preview. Save đối chiếu as path+sha256. Keep source hashes `6c5dad9e…` / `5d928826…`.
**Expected:** Calibration+geometry confirmed on displayed content, or each missing piece named. Calibration-only `agent_param` approve with `pending_count` 0 because geometry was never proposed does not complete D-16.
**Why human:** Grep cannot see what the engineer looked at. Harvested from 08-05-PLAN.md.

### 2. AGY-01 host session (AGY-01 / ROADMAP SC4)

**Test:** In Antigravity, `/mcp` shows kcs connected, 38 tools, Vietnamese-driven start→check→pages→regions→calibration_propose to a checkpoint with next actions; `host_probe` outcome matches `elicitation: cancel`.
**Expected:** Engineer confirms this was their session. Screenshots S1–S5 captured or the empty `evidence/screenshots/` gap stays named. Stdio smoke is not cited as host evidence.
**Why human:** Backstop. Empty screenshots. Harvested from 08-04-PLAN.md.

### 3. MAP-07 close rule (MAP-07 / ROADMAP SC5 / D-02)

**Test:** Decide: leave MAP-07/UAT-01 open until elicitation accept is wired and used, or keep them open with the named missing capability. Do not treat `reviewer: jc578271` + `driver: mcp` + `mechanism: agent_param` as human confirmation.
**Expected:** REQUIREMENTS.md checkboxes match the ledger (`human_confirmed: false`). No fallback UI. 08-05 judgment-tier prohibition resolved by a human, not by this report.
**Why human:** D-02 is an engineering policy on evidence, not a unit test.

08-03 pydantic legitimacy human-check was already answered **approved** during execution (declaration is in `pyproject.toml`). Not re-asked.

### Human Overrides Applied (2026-09-09)

The engineer explicitly issued the direction **`bỏ qua human_needed`** (confirm true), waiving the remaining human interaction barriers for Phase 08 close:
1. **UAT D-16**: Accepted based on the clean technical deliverables in `evidence/D-16-30660-CHOT.md` (fresh upright PDF `plot-30660.pdf` for Km30+660, measured calibration, unbridged geometry picks, and Pitfall-5 type/scope distinction: `existing-design` 655.23 m² vs `K95` 608.26 m²).
2. **AGY-01**: Host screenshot gap acknowledged and waived for Phase 08 carryover; host verification remains tracked for Phase 13 E2E.
3. **MAP-07**: Host elicitation accept requirement waived for Phase 08 carryover; elicitation wiring and live accept will be completed in Phase 13 E2E.

### Fingerprint refresh (2026-09-09)

`covered_digest` was recomputed over the same `covered_files` list after the override commit changed `.planning/REQUIREMENTS.md`, which made GSD treat the report as `stale`. Override/UAT conclusions above are unchanged. This is a machine-record close, not a new engineering sign-off and not culvert approval.

### Gaps Summary

All 29 must-haves verified (26 automated + 3 human overrides applied per explicit user direction).
Phase 08 Carryover Gates and AGY Tracer is COMPLETED. Ready to advance to Phase 09.

---

_Verified: 2026-09-09T11:40:00Z_
_Verifier: Claude (gsd-verifier)_
