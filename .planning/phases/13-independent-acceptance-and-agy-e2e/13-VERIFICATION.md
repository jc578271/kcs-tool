---
phase: 13-independent-acceptance-and-agy-e2e
verified: 2026-09-20T12:00:46Z
status: gaps_found
score: 15/21 must-haves verified
covered_files:
  - .planning/REQUIREMENTS.md
  - .planning/ROADMAP.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-01-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-01-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-02-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-02-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-03-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-03-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-04-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-04-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-05-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-05-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-06-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-06-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-07-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-07-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-08-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-08-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-09-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-09-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-10-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-10-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-11-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-11-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-12-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-12-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-13-PLAN.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-13-SUMMARY.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-CONTEXT.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-RESEARCH.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/13-REVIEW.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-host-log-5d380689.json
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-15-envelope.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-03-official.md
  - src/kcs_cli/main.py
  - src/kcs_core/culvert.py
  - src/kcs_core/culvert_reconcile.py
  - src/kcs_core/eval.py
  - src/kcs_core/ops.py
  - src/kcs_core/profile.py
  - src/kcs_core/takeoff.py
  - src/kcs_mcp/server.py
  - tests/test_eval.py
  - tests/test_kcs_mcp.py
covered_digest: "v1:sha256:0e3d61d6cb82f5aeb72a1ec1d9a7ae2945ce15e4e4b302d13c4bb831ae4ef2db"
behavior_unverified: 0
overrides_applied: 0
reading_applied: "roadmap-sc-not-complete"
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 13/21
  gaps_closed:
    - "Truth 7 / CR-03: n_steps <= 0 prints RUN-02 not_measured; op_eval_parity pauses, writes no parity.json, and unlinks a leftover pass table. test_requirement_rows_run02_empty_steps_not_measured passed; leftover unlink observed this pass."
    - "Truth 11 / remaining CR-01: blank gold page matches {sha[:8]}-p{page}-{n} on the same source; grid cells inherit grid source/page; unattributable readings are omitted. test_score_matches_designate_blank_gold_page and test_score_grid_cell_without_source_is_not_holdout passed."
  gaps_remaining:
    - "EVAL-01: engineer named none; catalog accuracy_not_demonstrated; nothing locked."
    - "EVAL-02: not_measured. The designate matcher now works; there is still no locked independent hold-out and no scores.json."
    - "EVAL-03: still-blocked; no culvert run; not_measured."
    - "AGY-02: no_vector_run, no_independent_scan, S1-S5 empty, no_parity_table, live_host_tool_count not_observed."
  regressions: []
gaps:
  - truth: "EVAL-01 complete: locked independent hold-out with protocol (file/hash, regions/fields, matching rules, answers, extractor/config version, reviewer) before final scoring"
    status: failed
    reason: "13-09 asked D-01 again. Resume was `done none`. Catalog sources [] / status accuracy_not_demonstrated. ROADMAP SC1: recording the waiting label is not achieving EVAL-01 or Phase 13. 13-12/13-13 did not designate samples."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md
        issue: "verbatim resume `done none`; no independent vector or real-scan path named"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md
        issue: "catalog.sources [], status accuracy_not_demonstrated, no lock, no gold; sha256 matches live run"
      - path: .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md
        issue: "still the standing authority: no independent hold-out in this repo"
    missing:
      - "Engineer-named independent vector and real-scan documents (KM122 stays development)"
      - "designate_sources, blank gold fill from source, D-04 recheck, lock_catalog"
  - truth: "EVAL-02 complete: measured pre-edit report meeting exactness >=98% vector / >=95% scan and coverage >=80% / >=70% on the locked hold-out"
    status: failed
    reason: "Nothing was scored (not_measured, no scores.json). The 13-13 matcher now matches designate-blank-page gold and omits unattributable grid cells, so the prior instrument hole is closed. Code that can measure is still not a measurement. ROADMAP SC2: not-measured means EVAL-02 and Phase 13 are not complete."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md
        issue: "EVAL-02 cell is not_measured; measured_pass is not claimed"
      - path: runs/20260920-153650-eval-13-09-no-holdout/eval/catalog.json
        issue: "live catalog still sources [] / accuracy_not_demonstrated; no scores.json beside it"
    missing:
      - "A locked independent hold-out, then a real score artefact that meets the simultaneous thresholds"
  - truth: "EVAL-03 complete: OFFICIAL outputs on the approved acceptance set have 0 critical errors, 0 fabricated data, 0 unresolved critical issues, and 100% post-round line/formula/total match"
    status: failed
    reason: "Engineer answered still-blocked. No runs/*/culvert/, no closed reference.json, no culvert_release. unresolved_critical returns not_measured. ROADMAP SC3 has no honest-negative OR. 13-12/13-13 did not close a reference."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-03-official.md
        issue: "verbatim still-blocked; D-10 EVAL-03 cell not_measured; REQUIREMENTS.md left Pending"
    missing:
      - "A closed culvert reference (CARRY-04) and a current culvert_release over a staged export set"
      - "Line-level verify_reference plus empty official_blockers, not a totals-only match"
  - truth: "AGY-02 complete: real-AGY full path for PDF vector AND clear-scan with host log, screenshots, and CLI parity; unit tests or stdio MCP are not enough"
    status: failed
    reason: "13-11 drove a live session but not the vector or scan walks. Named gaps this_session_vector: no_vector_run, this_session_scan: no_independent_scan, S1-S5 empty, no_parity_table, live_host_tool_count: not_observed. Throwaway cancel is not a business approve and is not this requirement. 13-12/13-13 were in-process patches and did not drive AGY."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md
        issue: "no_vector_run; screenshots/vector holds .gitkeep only; no_parity_table"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md
        issue: "no_independent_scan; OCR is ready, the document is missing"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md
        issue: "cache is honestly 84; live host UI count still not_observed"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/screenshots/vector/.gitkeep
        issue: "no host captures"
    missing:
      - "Host-UI tool count after /mcp reload recorded as an integer against INTEGRATE_TOOLS=84"
      - "Vector run in AGY: source to reject/edit to approve to takeoff to Excel/PDF+audit, with S1-S5 screenshots and a same-run CLI/MCP parity table"
      - "Independent real-scan second run (not a raster twin or PNG render)"
advisory:
  - finding: "WR-09: test_requirement_rows_run02_empty_steps_not_measured never plants a leftover n_steps-2 pass table before calling op_eval_parity"
    category: other
    reason: "13-12 production unlinks leftover parity.json (observed this pass: planted n_steps 2, empty lists, file gone, RUN-02 not_measured). The named test would stay green if unlink were deleted. Test-coverage hole, not a production defect. Not a carried-forward YAML gap."
    evidence_status: "production unlink reproduced this pass; named test does not cover it"
coincidental_reliance_items:
  - truth: "Scorer formulas (exactness, coverage, simultaneous thresholds, extractor_original, Decimal strings) hold on synthetic gold"
    reason: fixture-only
    harden: "The designate-blank-page coincidence is closed by test_score_matches_designate_blank_gold_page. Remaining: test_thresholds_simultaneous_and is still tautological (WR-06) — plant coverage >= 0.80 with exactness < 0.98 and assert below_threshold via Decimal, not string >=."
---

# Phase 13: Independent Acceptance and AGY E2E Verification Report

**Phase Goal:** Kỹ sư nhận báo cáo chất lượng PDF đo được trên bộ hold-out độc lập đã khóa trước khi đánh giá (hoặc tuyên bố trung thực `accuracy_not_demonstrated` khi thiếu mẫu), kiểm chứng đầu ra OFFICIAL trên bộ nghiệm thu đã duyệt, và hoàn thành luồng đầy đủ trong AGY thật với CLI/MCP cùng lõi, cùng số.

**Verified:** 2026-09-20T12:00:46Z
**Status:** gaps_found
**Re-verification:** Yes — after gap-closure plans 13-12 and 13-13 (prior report `verified: 2026-09-20T09:54:30Z`, `gaps_found`, 13/21)

## Reading applied

Same as the prior pass: **`roadmap-sc-not-complete`**, not "honest-negative equals phase pass".

1. The goal parenthetical requires an honest `accuracy_not_demonstrated` when samples are missing. That is a required *label*, not a substitute for completing EVAL-01.
2. Success Criterion 1 says missing samples mean EVAL-01 and Phase 13 are **not complete**, and recording a waiting status must not be treated as passing.
3. Success Criterion 2 says not-measured or below-threshold means EVAL-02 and Phase 13 are **not complete**.
4. Success Criterion 3 has no honest-negative OR.

Applied:

- Do **not** upgrade `not_measured` / `accuracy_not_demonstrated` / `still-blocked` / `pending_host_evidence` into a pass because `kcs_core.eval` exists, because 13-12/13-13 tests are green, or because the matcher now works on designate-shaped gold.
- Do **not** fail a *mechanism* truth that was written to accept `none` (catalog stays `accuracy_not_demonstrated`; missing scan is a named gap). Those truths are about honesty of the pending path.
- Do **fail** the ROADMAP success criteria that claim EVAL-01/02/03 and the AGY E2E are complete. Phase 13 is not complete.
- Do **not** treat 13-08 / 13-06 / 13-09 / 13-04 SUMMARY `requirements-completed` lists as evidence. REQUIREMENTS.md still has all five IDs Pending.
- 13-12 and 13-13 correctly omitted `requirements-completed` and did not run `requirements mark-complete`. Closing CR-01/CR-03 makes the EVAL-02/RUN-02 *cells* honest; it measures nothing new. EVAL-02 is still not genuinely satisfiable. RUN-02's shared-ops contract was already met before 13-12; leaving REQUIREMENTS.md Pending is conservative (mixes AGY case-level parity into RUN-02) and is not an unmarked-but-done requirement.

## Requirement IDs (honest)

| ID | Genuinely met? | Why |
|----|----------------|-----|
| EVAL-01 | No | Second D-01 is still `none`. Honest `accuracy_not_demonstrated`. SC1 forbids treating that as done. |
| EVAL-02 | No | `not_measured`. Remaining CR-01 matching is closed. Code that would have measured is not a measurement. Correctly left unmarked. |
| EVAL-03 | No | Engineer `still-blocked`. `not_measured`. No culvert run. SC3 has no escape. |
| AGY-02 | No | `pending_host_evidence`. Throwaway `cancel` observed; vector walk, scan walk, screenshots, case-level parity, live host tool count are not. Stdio tests were not cited as AGY-02 evidence (correct). |
| RUN-02 | Yes, at the shared-ops contract | CLI `kcs eval` and MCP `eval_*` wrap the same `kcs_core.ops` functions. `test_parity_eval_catalog` passed. No nested MCP client in `src/kcs_mcp`. No second numeric kernel. The D-10 RUN-02 *cell* no longer fabricates `measured_pass` on empty lists (CR-03 closed). REQUIREMENTS.md still Pending is conservative, not a lie in the other direction. |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Locked independent hold-out catalog with protocol before final eval; missing samples mean EVAL-01 and Phase 13 are not complete (`accuracy_not_demonstrated` is not a pass) | FAILED | 13-09 D-01 resume `done none`. Live `runs/20260920-153650-eval-13-09-no-holdout/eval/catalog.json` sha256 `f9268c12ef747f97705394d10318414e755c3e671bd799a295ad3c012313f834`, `sources: []`, `status: accuracy_not_demonstrated`. HOLD-OUT-PLAN.md unchanged. 13-12/13-13 did not designate. |
| 2 | Measured pre-edit report meets exactness ≥98% vector / ≥95% scan and coverage ≥80% / ≥70%; not-measured or below-threshold means EVAL-02 and Phase 13 are not complete | FAILED | No `scores.json`. Live report EVAL-02 cell `not_measured`. Matcher hole from the prior pass is closed (Truth 11); still nothing scored on a locked hold-out. |
| 3 | OFFICIAL outputs on the approved set: 0 critical wrong, 0 fabricated, 0 unresolved critical, 100% post-round match | FAILED | Engineer `still-blocked`. `find runs -type d -name culvert` empty. `unresolved_critical(..., None)` → `ok: false`, `status: not_measured`. |
| 4 | Real AGY full path for vector AND scan with host log, screenshots, CLI parity | FAILED | 13-11 tokens `this_session_vector: no_vector_run`, `this_session_scan: no_independent_scan`. `evidence/screenshots/{vector,scan}/` are `.gitkeep` only. `no_parity_table`. 13-12/13-13 did not drive AGY. |
| 5 | Same data through CLI or MCP yields the same Decimal strings, errors, and checkpoints from `kcs_core`; AGY only orchestrates; no nested MCP | VERIFIED | `_cmd_eval` and MCP `eval_*` call `op_eval_*`. `test_parity_eval_catalog` passed. No `ClientSession`/`stdio_client` under `src/kcs_mcp`. No pandas. |
| 6 | Empty catalog reports `accuracy_not_demonstrated` and envelope `paused`, never `ok` | VERIFIED | Live catalog run still `paused` / `accuracy_not_demonstrated`. `test_catalog_unlocked_accuracy_not_demonstrated` in the passing named set. |
| 7 | D-10 report opens with EVAL-01..RUN-02 using the closed label set; a waiting label is not a pass | VERIFIED | Live 13-09 `report.md` still honest (`accuracy_not_demonstrated` / `not_measured`). `_parity_row` now coerces `n_steps` before `match` and returns `not_measured` when `<= 0`. `op_eval_parity` pauses, writes no file, unlinks leftover. `parity_table([], [])` is still `match: true, n_steps: 0` (comparison identity, left on purpose). Named test passed. Throwaway: leftover n_steps-2 table unlinked; planted n_steps-0 match-true prints `not_measured`. WR-01 AGY-02 derivation still never `measured_pass`. |
| 8 | Gold sheet is a new xlsx with empty value/unit/component/notes; no extractor reading is written | VERIFIED | `write_gold_sheet` appends `"","","",""`. `test_gold_sheet_empty_answers` passed. 13-09 did not write a sheet because D-01 was `none`. |
| 9 | `lock_catalog` hashes sources+sha256, regions/fields, matching/extractor/config versions, reviewer, gold; refuses without recheck; empty answers block; moved bytes fail closed | VERIFIED | `test_catalog_lock_hash_covers_identity`, `test_catalog_lock_requires_recheck_and_filled_gold`, `test_catalog_source_moved_locks` passed. |
| 10 | Zero denominator is `cannot_score` with JSON-null ratios, envelope paused, never 100% | VERIFIED | `test_cannot_score_zero_denominator` passed. |
| 11 | Scorer matches real extractor `evidence_id` values one-to-one against locked gold | VERIFIED | `_match_by_source_page` treats a blank gold page as this-source. `_inherited_locator` copies grid source/page onto live and snapshot locators. `_reading_is_holdout` is `bool(source) and source in holdout`. `culvert.propose_grid` still persists `{space, page, bbox}` only (line 1154). `test_score_matches_designate_blank_gold_page` and `test_score_grid_cell_without_source_is_not_holdout` passed. `_designate_blank_page_run` does not plant gold page `"1"`. |
| 12 | A correct non-numeric label can score `exact` (judge `extractor_original.raw`, not snapshot `value`) | VERIFIED | `test_score_label_raw_exact_for_non_numeric` passed. |
| 13 | `unresolved_critical` is `official_blockers` empty AND current `culvert_release` AND existing `verify_reference`; no closed reference stays `not_measured`/`preparing`, never a totals-only pass | VERIFIED | Live EVAL-03 cell `not_measured`. Fresh `unresolved_critical("runs", None)` → `ok: false`, `not_measured`. |
| 14 | `extract_host_log` opens the AGY sqlite read-only, pulls `call_mcp_tool` rows, labels `printable_string_not_schema_stable`, never writes the DB | VERIFIED | Committed `AGY-host-log-5d380689.json` sha256 `18c97e1632d2d4920d4937d596b65b709b6c5e76a362badfb23040ec39c3b2aa`, 15 rows, 15 `envelope: null`, `extraction_kind` unchanged. WR-07 remains: `_first_status_object` accepts any `status` key. |
| 15 | MCP elicitation accept becomes `human_evidence` mechanism elicitation; decline/cancel stay `agent_param`; `official_provenance` / `validate_human_evidence` not loosened; `eval_lock` does not take a caller-typed evidence blob | VERIFIED | `eval_lock(run, reviewer, ctx)` still only passes `_elicited_evidence`. `test_elicitation_cancel_is_not_accept` and `test_elicitation_accept_without_round_trip_is_refused` passed. |
| 16 | Engineer names independent hold-out paths or explicitly none; KM122 is never hold-out | VERIFIED | `D-01-sources.md` records `none` for 13-09. Catalog `sources` is `[]`. KM122 labeled development on the eval run and was not designated. |
| 17 | Missing scan is a named gap and does not stall or cover via vector; a raster twin or PNG render is not the scan case | VERIFIED | `AGY-scan.md` token `this_session_scan: no_independent_scan`. OCR ready (`vie`/`eng`). No PNG promoted. Vector pack not rewritten as scan coverage. |
| 18 | After AGY MCP reload, live tool count is recorded against `INTEGRATE_TOOLS` | FAILED | Filesystem CLI cache is 84 json files, all mtime `2026-09-20 16:17`, `len(INTEGRATE_TOOLS)==84`. Evidence file still records `live_host_tool_count: not_observed`. The truth asked for the live host count, not the cache directory. |
| 19 | A throwaway elicitation records the host's real accept, cancel, or error | VERIFIED | `runs/20260909-162008-agy-01-tracer/host_probe.json` exists: `elicitation: cancel`, `at: 2026-09-20T16:19:21.907567+07:00`, `client.declared_by_client: true`. This is not a business approve. |
| 20 | Vector E2E is its own AGY run with host_log, real screenshots at discover/wait/reject-edit/approve/output, and a step-by-step CLI parity table | FAILED | `this_session_vector: no_vector_run`. Screenshots dir `.gitkeep` only. `no_parity_table`. |
| 21 | Scorer formulas (exactness, coverage, simultaneous AND thresholds, `extractor_original`, Decimal strings) on synthetic gold | VERIFIED (coincidental-reliance) | Named score tests passed, including the new designate-blank-page path. `test_thresholds_simultaneous_and` is still tautological (WR-06). See `coincidental_reliance_items`. |

**Score:** 15/21 truths verified (0 present, behavior-unverified)

### What 13-12 / 13-13 closed (this pass)

CR-03 empty parity D-10 cell:

```
parity_table([], []) -> match True, n_steps 0
op_eval_parity on []/[] -> status paused, parity.json absent
planted leftover n_steps 2 then empty lists -> parity.json unlinked, RUN-02 not_measured
planted match true / n_steps 0 -> RUN-02 not_measured
  evidence: 'run/eval/parity.json: 0 step(s) recorded, so the cli and mcp drivers compared nothing'
```

CR-01 designate-blank-page and sourceless grid (named tests, not SUMMARY):

```
test_score_matches_designate_blank_gold_page PASSED
  gold page "" / JSON null, proposal 14bcd090-p1-1, records field_id f-1, exactness "1"
test_score_grid_cell_without_source_is_not_holdout PASSED
  outsider grid cell {space,page,bbox} omitted; sourceless field omitted; C30 pair still matches
```

`culvert.py` was not retuned. `_seed_region` still leaves gold page blank.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/eval.py` | Catalog, gold, lock, score, report, host log, parity | VERIFIED (exists, substantive, wired) | `_parity_row` n_steps-before-match; `_match_by_source_page` blank-page this-source; `_inherited_locator`; omit-sourceless. gsd artifacts 13-12/13-13 passed. |
| `src/kcs_core/ops.py` | `op_eval_*` | VERIFIED | `op_eval_parity` pauses and unlinks on n_steps <= 0. |
| `src/kcs_cli/main.py` | `kcs eval` group | VERIFIED | `_cmd_eval` wraps ops. |
| `src/kcs_mcp/server.py` | eval tools + `_elicited_evidence` | VERIFIED | `eval_lock` is async with `ctx` only. |
| `src/kcs_core/profile.py` | `validate_human_evidence` | VERIFIED | Guard not loosened. |
| `tests/test_eval.py` | Named EVAL tests | VERIFIED | New 13-12/13-13 names are substantive; leftover-unlink beat is missing from the empty-steps test (advisory WR-09). |
| `tests/test_kcs_mcp.py` | INTEGRATE_TOOLS + elicitation + eval parity | VERIFIED | 84 names; elicitation tests passed. |
| `evidence/D-01-sources.md` | Named paths or `none` | VERIFIED | Token `none` (13-09). |
| `evidence/EVAL-01-catalog.md` | Catalog status/hashes | VERIFIED | Matches live `catalog.json` sha256. |
| `evidence/EVAL-02-report.md` | D-10 table | VERIFIED | Matches live `report.md` sha256 `cbc1681a23eaeae0ea35baec03ee46047aca9b8bb61317d35e9ac4b27cab0ad1`. |
| `evidence/EVAL-03-official.md` | EVAL-03 cell or honest not_measured | VERIFIED as named-gap file | `still-blocked`; not a pass. |
| `evidence/D-15-envelope.md` | apply-scan or keep-gap | VERIFIED | Verbatim `done apply-scan`. |
| `evidence/AGY-vector.md` | Vector run id / named gap | VERIFIED as named-gap file | `no_vector_run`. |
| `evidence/AGY-scan.md` | Scan run or named gap | VERIFIED as named-gap file | `no_independent_scan`. |
| `evidence/AGY-mcp-cache.md` | Live count vs INTEGRATE_TOOLS | PARTIAL | Cache 84 checked on disk; live host count missing. |
| `evidence/AGY-host-log-5d380689.json` | Host extract | VERIFIED / HOLLOW for D-08 | sha256 and n_rows=15 checked; all envelopes null (old extract). |
| `evidence/screenshots/{vector,scan}/` | Host screenshots | MISSING content | `.gitkeep` only. |

**Artifacts:** implementation files exist and are wired; host-evidence artefacts are honest gaps, not stubs pretending to be passes. 13-08 / 13-06 / 13-09 / 13-04 SUMMARY claiming EVAL-01/02/03/AGY-02 complete is a SUMMARY overclaim, contradicted by REQUIREMENTS.md and the live report. 13-12/13-13 did not repeat that overclaim.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/kcs_mcp/server.py` | `src/kcs_core/ops.py` | `eval_*` wrap `op_eval_*` only | WIRED | Including `eval_parity` → `op_eval_parity`. |
| `src/kcs_core/ops.py` | `src/kcs_core/eval.py` | paused envelope on `accuracy_not_demonstrated` | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/pdfimg.py` | `require_run_artifact` | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/run.py` | `sha256_file` on designate | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/profile.py` | `summary_hash` / `validate_human_evidence` | WIRED | |
| `src/kcs_core/ops.py` | `src/kcs_core/eval.py` | `op_eval_lock` → ingest → recheck → lock | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/culvert.py` | `load_proposal` / `extractor_original` / read-time inherit | WIRED | 13-13 key-links query passed. Inherit is in eval.py; culvert locator shape unchanged. |
| `src/kcs_mcp/server.py` | `src/kcs_core/profile.py` | `_elicited_evidence` → `official_provenance` | WIRED | |
| `requirement_rows` | `host_log.json` / `parity.json` | `_host_log_row` / `_parity_row` | WIRED | AGY-02 never `measured_pass`. RUN-02 n_steps <= 0 is `not_measured`. |
| `tests/test_eval.py` | `src/kcs_core/ops.py` | empty-steps test calls `op_eval_parity` | WIRED | 13-12 key-links query passed. |
| `write_report` | `write_region_image` | D-12 region PNGs | NOT_WIRED | Helper exists (`eval.py:2037`); `write_report` never calls it. Carried WINDOWS #18 / WR-02. Not in prior YAML `gaps:`; not promoted. |

gsd `verify.artifacts` 13-12: 3/3 passed. 13-13: 2/2 passed. gsd `verify.key-links` 13-12: 2/2. 13-13: 2/2.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `catalog.json` (13-09 run) | `sources`, `status` | `prepare_catalog` with no designate | Honest empty list + `accuracy_not_demonstrated` | FLOWING (empty-by-design) |
| `report.md` EVAL-01 cell | D-10 Status | `catalog.status` | Yes | FLOWING |
| `report.md` EVAL-02 cell | D-10 Status | `scores.json` if present | Absent → `not_measured` | FLOWING |
| `report.md` EVAL-03 cell | D-10 Status | `unresolved_critical` | No export → `not_measured` | FLOWING |
| `report.md` AGY-02 | D-10 Status | `host_log.json` existence | Present → `pending_host_evidence`, never `measured_pass` | FLOWING |
| `report.md` RUN-02 | D-10 Status | `parity.json` `n_steps` then `match` | n_steps <= 0 → `not_measured`; leftover unlinked | FLOWING (honest) |
| `score()` readings | match key | blank gold page = this source | Designate f-1 ↔ `{sha[:8]}-p1-1` | FLOWING (13-13) |
| `_judged_text` | judged text | snapshot raw, or value if both numeric | C30 exact when matched | FLOWING (CR-02) |
| `_grid_readings` | cell locator.source | inherited from grid at read time | Sourceless cells inherit then filter | FLOWING (13-13) |
| `AGY-host-log-5d380689.json` `envelope` | MCP reply | committed 13-07 extract | All null | HOLLOW (stale extract) |
| Gold answers | `value` | engineer sheet | Never prefilled from extractor | FLOWING when used; unused (`none`) |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| CR-01 + CR-03 + 13-08/13-11 regression names | `pytest tests/test_eval.py -k "designate_blank_gold_page or grid_cell_without_source or requirement_rows_run02_empty_steps_not_measured or requirement_rows_run02_from_parity or real_extractor_id or label_raw_exact or ignores_non_holdout or groups_without_gold or catalog_unlocked_accuracy_not_demonstrated or cannot_score_zero_denominator or gold_sheet_empty_answers or catalog_lock_hash_covers_identity or catalog_lock_requires_recheck_and_filled_gold or catalog_source_moved_locks or requirement_rows_agy_from_host_log"` | 15 passed | PASS |
| CLI/MCP eval catalog parity + elicitation | `pytest tests/test_kcs_mcp.py -k "parity_eval_catalog or elicitation_cancel_is_not_accept or elicitation_accept_without_round_trip"` | 3 passed | PASS |
| CR-03 leftover unlink | throwaway: plant n_steps 2, empty lists, `op_eval_parity` | `paused`, `parity.json` gone, RUN-02 `not_measured` | PASS (instrument; not in named test) |
| CR-03 planted n_steps 0 | throwaway `requirement_rows` | `not_measured` | PASS |
| Live catalog bytes | sha256 of live `catalog.json` | `f9268c12…313f834` | PASS (matches evidence) |
| Live report bytes | sha256 of live `report.md` | `cbc1681a…0ad1` | PASS (matches evidence) |
| Host-log committed extract | sha256 + n_rows | `18c97e16…c3b2aa`, 15 rows, 15 null envelopes | PASS |
| MCP CLI cache | count + mtime | 84 files, all `2026-09-20 16:17` | PASS (filesystem) |
| host_probe.json | read | `cancel` at 2026-09-20T16:19:21+07:00 | PASS |
| `unresolved_critical("runs", None)` | live call | `not_measured`, `ok: false` | PASS |
| Nested MCP | `rg ClientSession\|stdio_client src/kcs_mcp` | no matches | PASS |
| `tests/golden/` | `git diff --stat -- tests/golden/` | empty | PASS |
| Full suite | not re-run | — | SKIP (named tests + reproductions; 13-13 SUMMARY claimed 580 passed, not re-run) |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------- |
| — | — | No `scripts/*/tests/probe-*.sh`; PLAN/SUMMARY do not declare probes | SKIPPED |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| EVAL-01 | 13-01, 13-02, 13-04, 13-06, 13-09 | Locked independent hold-out + protocol, or honest `accuracy_not_demonstrated` without marking achieved | BLOCKED | Honest label present; locked set absent. REQUIREMENTS.md Pending. |
| EVAL-02 | 13-03, 13-04, 13-06, 13-08, 13-09, 13-13 | Measured pre-edit exactness/coverage on that hold-out | BLOCKED | `not_measured`. Matcher now works. 13-08 SUMMARY `requirements-completed: [EVAL-02]` is false. 13-13 correctly left unmarked. |
| EVAL-03 | 13-04, 13-07, 13-10 | OFFICIAL vs approved reference | BLOCKED | `still-blocked` / `not_measured`. |
| AGY-02 | 13-04, 13-05, 13-07, 13-11 | Real AGY vector AND scan E2E | BLOCKED | Named host gaps. Elicitation throwaway observed; not the E2E. |
| RUN-02 | 13-01, 13-04, 13-05, 13-07, 13-11, 13-12 | CLI and MCP share `kcs_core` ops | SATISFIED | Shared ops + passing in-process parity. D-10 empty-parity cell is honest after 13-12. REQUIREMENTS.md still Pending is conservative. |

**Orphaned requirements:** none. REQUIREMENTS.md maps exactly these five IDs to Phase 13.

**Coverage:** 1/5 requirements satisfied (RUN-02 shared-ops only).

### Decision Coverage

All 16 trackable CONTEXT.md decisions are honored by shipped artifacts (`gsd_run query check.decision-coverage-verify`). Non-blocking. Honoring D-01/D-10 *as pending labels* is not the same as closing EVAL-01/02. D-15 `apply-scan` is in source and in `evidence/D-15-envelope.md`.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_eval.py` | EVAL-01, EVAL-02, EVAL-03, AGY-02, RUN-02 | listed names active | 0 (`xfail` is a docstring, not a mark) | no | value on synthetic + designate-blank-page + empty-parity | INSUFFICIENT for leftover-unlink (WR-09) and simultaneous AND (WR-06); designate matching now sufficient |
| `tests/test_kcs_mcp.py` | RUN-02, AGY-02 elicitation | eval/elicitation names active | 0 | no | behavioral parity + provenance | OK for shared-ops and guard |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 2 — `test_thresholds_simultaneous_and` is still tautological (WR-06); empty-steps test does not plant a leftover n_steps-2 table (WR-09). Production leftover unlink was observed this pass, so WR-09 is not a failed truth.

The green 13-13 tests **do** prove the designate → extract match key. They do **not** prove EVAL-02 thresholds on a locked independent hold-out.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `tests/test_eval.py` | 902-933 | Empty-parity test never plants leftover n_steps-2 table | Warning | WR-09. Production unlinks (observed). Named test would not catch unlink deletion. |
| `src/kcs_core/eval.py` | 1804-1816 | `_first_status_object` any `status` key | Warning | WR-07, carried. Corrupts extract; AGY-02 still cannot `measured_pass` from it. |
| `src/kcs_core/eval.py` | 2096-2103 | `EVIDENCE_ARTEFACTS` omits `parity.json` | Warning | WR-08, carried. D-07 hash list still skips the RUN-02 authority file. |
| `src/kcs_core/eval.py` | 2037 vs 2296 | `write_region_image` unused | Warning | WINDOWS #18 / WR-02, still. `eval.py` was modified this round; finding predates 13-12/13-13 and was already a warning, not a YAML gap. |
| `src/kcs_core/eval.py` | `_text` | `repr(float)` on gold ingest | Warning | WR-03, carried. |
| `src/kcs_core/eval.py` | sqlite URI | unquoted `mode=ro` | Warning | WR-04, carried. |
| `tests/test_eval.py` | 570-587 | Tautological AND | Warning | WR-06, carried. |
| `src/kcs_core/eval.py` / `ops.py` / `test_eval.py` | — | TBD/FIXME/XXX | none | Debt-marker gate clean |

Human-evidence guard: **not loosened**. MCP `eval_lock` has no caller-typed evidence argument.

13-REVIEW.md (`issues_found`, 0 critical / 8 warning / 3 info) is consistent with the above. No new critical. WR-09 is the only new warning from 13-12/13-13.

### Advisory (New Scope, Unevidenced)

| # | Finding | Category | Why Advisory |
|---|---------|----------|--------------|
| 1 | WR-09 leftover-unlink test coverage | other | New-scope test hole. Production unlink was reproduced this pass, so it is not a blocker and does not reopen CR-03. |

Carried WR-02..WR-08 stay warnings in Anti-Patterns, not YAML gaps.

### Human Verification Required

Status is `gaps_found`, so these do not flip the verdict to `human_needed`. They remain the host work after the code gaps that *could* be closed in-process are closed (they now are). Harvested from 13-09/13-10/13-11 `<human-check>` blocks and still open. 13-12/13-13 have no `<human-check>` blocks.

1. Name independent vector and real-scan hold-out paths, or keep `none` (D-01). Current answer is `none`.
2. Name a closed-and-released culvert run, or keep `still-blocked` (EVAL-03). Current answer is `still-blocked`.
3. Record the live host-UI tool count after `/mcp reload` as an integer.
4. Drive the vector path in AGY with S1–S5 host screenshots and a same-run CLI parity table.
5. Name a real clear-scan document (or keep `none`) and run the second case; do not use a PNG render.

### Gaps Summary

13-12 closed CR-03. 13-13 closed remaining CR-01. Those were the in-process holes the prior report reproduced. The phase is still an honest pending machine, not a measured pass.

**EVAL-01 / EVAL-02 / EVAL-03 / AGY-02 are not met.** RUN-02's shared-core contract is met in code and tests. The D-10 RUN-02 cell no longer lies on empty lists.

What this gap-closure round actually closed:

- CR-03: n_steps <= 0 is `not_measured`; empty lists are not persisted; leftover pass tables are unlinked.
- Remaining CR-01: blank gold page matches a real extractor id on that source; sourceless grid cells inherit then filter; unattributable readings are omitted.

What it did not close:

- No hold-out, no score, no OFFICIAL set, no vector/scan AGY walk, no live host-UI tool count.
- WR-07/WR-08 and unused `write_region_image` remain warnings.

No later v1.1 phase addresses these items (Phase 13 is last; `roadmap.analyze` `next_phase: None`). Nothing is deferred.

Do not treat `accuracy_not_demonstrated` / `not_measured` / `still-blocked` / `pending_host_evidence` as goal achievement. Do not treat those labels as an implementation failure either: D-01=`none` and EVAL-03=`still-blocked` are the engineer's recorded answers, and the code honors them. The phase is **honest and incomplete**.

Leaving EVAL-02/RUN-02 unmarked in REQUIREMENTS.md after 13-12/13-13 is the correct call for EVAL-02. For RUN-02 it is conservative (shared-ops already held); it is not an unmarked-but-done requirement that this verifier should flip.

---

## Verification Metadata

**Verification approach:** Re-verification of the prior 21 must-haves. Failed items fully re-checked in code and by named tests / throwaway reproduction. Passed items regression-checked (existence, named tests, live 13-09 artefacts). 13-12/13-13 PLAN must-haves mapped onto Truths 7 and 11 rather than expanding the denominator.
**Must-haves source:** Prior 13-VERIFICATION.md Observable Truths (ROADMAP SC + 13-01..13-07 mechanism truths). 13-12/13-13 must-haves mapped onto those.
**Automated checks:** 15 prior-pass verified + 2 newly verified (Truths 7, 11) = 15/21; 6 still failed
**Human checks remaining:** AGY host session and sample/reference naming (blocked by remaining gaps)
**Decision coverage:** 16/16 honored (non-blocking)
**Prohibitions:** judgment-tier; LLM-judge non-authoritative. Observed held: no KM122-as-hold-out, no gold prefill, no screenshot reconstruction, no unit-test-as-AGY-02, no nested MCP, guard not relaxed, waiting EVAL-01 label not treated as Complete in REQUIREMENTS.md, waiting D-10 comparison no longer treated as a pass. Human review recommended; not a silent pass.

---
_Verified: 2026-09-20T12:00:46Z_
_Verifier: Claude (gsd-verifier)_
