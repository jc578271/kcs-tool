---
phase: 13-independent-acceptance-and-agy-e2e
verified: 2026-09-20T09:54:30Z
status: gaps_found
score: 13/21 must-haves verified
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
covered_digest: "v1:sha256:4526f778c4f2f4512b12527603a65f4a9c58ec0c48954490b47c285799cba0d7"
behavior_unverified: 0
overrides_applied: 0
reading_applied: "roadmap-sc-not-complete"
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 12/21
  gaps_closed:
    - "Truth 12: a correct non-numeric label (C30) scores exact via extractor_original.raw (CR-02). _judged_text and test_score_label_raw_exact_for_non_numeric passed."
    - "Truth 19: throwaway host_probe on 2026-09-20T16:19:21+07:00 recorded elicitation cancel in runs/20260909-162008-agy-01-tracer/host_probe.json (file checked, not inherited from 13-07 prose)."
    - "MCP cache count honesty: 84 schemas dated 2026-09-20 16:17, matching len(INTEGRATE_TOOLS)=84. The prior 58-vs-84 fabrication is gone."
    - "WR-01: AGY-02 D-10 cell is derived from host_log.json as pending_host_evidence and never measured_pass."
    - "D-15 apply-scan is in extract_host_log. Re-extract of the real 5d380689 db (read-only, hash unchanged) found 2/15 envelopes; the committed evidence JSON is still the old all-null 13-07 extract."
  gaps_remaining:
    - "EVAL-01: engineer named none again; catalog accuracy_not_demonstrated; nothing locked."
    - "EVAL-02: not_measured. Independently, score() still cannot match designate-seeded gold (blank page) to a real {sha[:8]}-p{page}-{n} proposal."
    - "EVAL-03: still-blocked; no culvert run; not_measured."
    - "AGY-02: no_vector_run, no_independent_scan, S1-S5 empty, no_parity_table, live_host_tool_count not_observed."
    - "Truth 7 regression: empty parity_table([], []) is match true / n_steps 0, and _parity_row prints RUN-02 measured_pass."
  regressions:
    - "Truth 7 / CR-03: after 13-11 derived RUN-02 from parity.json, two empty step lists persist as measured_pass with evidence '0 step(s) agree'. Previously the cell was hardcoded not_measured and could not fabricate a pass. eval.py was modified after the prior verified timestamp."
gaps:
  - truth: "EVAL-01 complete: locked independent hold-out with protocol (file/hash, regions/fields, matching rules, answers, extractor/config version, reviewer) before final scoring"
    status: failed
    reason: "13-09 asked D-01 again. Resume was `done none`. Catalog sources [] / status accuracy_not_demonstrated. ROADMAP SC1: recording the waiting label is not achieving EVAL-01 or Phase 13."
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
    reason: "Nothing was scored (not_measured, no scores.json). Independently, the 13-08 matcher is dead on the designate path: gold page is blank by design and _match_by_source_page requires a page. 13-08 tests pass only because they plant page: \"1\"."
    artifacts:
      - path: src/kcs_core/eval.py
        issue: "_seed_region sets page None; _match_by_source_page returns None when page is missing; reproduced extra_proposal / exactness 0 / coverage 0"
      - path: tests/test_eval.py
        issue: "_real_id_score_run plants page: \"1\" on gold (line ~1230), which hides the designate path"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md
        issue: "EVAL-02 cell is not_measured; measured_pass is not claimed"
    missing:
      - "Treat a blank gold page as 'this source' rather than 'no match'"
      - "Copy grid-level source/page onto cell locators; fail closed on an unattributable reading"
      - "A locked independent hold-out, then a real score artefact that meets the simultaneous thresholds"
  - truth: "EVAL-03 complete: OFFICIAL outputs on the approved acceptance set have 0 critical errors, 0 fabricated data, 0 unresolved critical issues, and 100% post-round line/formula/total match"
    status: failed
    reason: "Engineer answered still-blocked. No runs/*/culvert/, no closed reference.json, no culvert_release. unresolved_critical returns not_measured. ROADMAP SC3 has no honest-negative OR."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-03-official.md
        issue: "verbatim still-blocked; D-10 EVAL-03 cell not_measured; REQUIREMENTS.md left Pending"
    missing:
      - "A closed culvert reference (CARRY-04) and a current culvert_release over a staged export set"
      - "Line-level verify_reference plus empty official_blockers, not a totals-only match"
  - truth: "AGY-02 complete: real-AGY full path for PDF vector AND clear-scan with host log, screenshots, and CLI parity; unit tests or stdio MCP are not enough"
    status: failed
    reason: "13-11 drove a live session but not the vector or scan walks. Named gaps this_session_vector: no_vector_run, this_session_scan: no_independent_scan, S1-S5 empty, no_parity_table, live_host_tool_count: not_observed. Throwaway cancel is not a business approve and is not this requirement."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md
        issue: "no_vector_run; screenshots/vector holds .gitkeep only; no_parity_table"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md
        issue: "no_independent_scan; OCR is ready, the document is missing"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md
        issue: "cache is now honestly 84; live host UI count still not_observed"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/screenshots/vector/.gitkeep
        issue: "no host captures"
    missing:
      - "Host-UI tool count after /mcp reload recorded as an integer against INTEGRATE_TOOLS=84"
      - "Vector run in AGY: source to reject/edit to approve to takeoff to Excel/PDF+audit, with S1-S5 screenshots and a same-run CLI/MCP parity table"
      - "Independent real-scan second run (not a raster twin or PNG render)"
  - truth: "D-10 report: a waiting comparison is not a pass (RUN-02 cell must not print measured_pass for n_steps 0)"
    status: failed
    reason: "parity_table([], []) returns match true / n_steps 0. _parity_row treats any truthy match as measured_pass. Reproduced: status measured_pass, evidence '0 step(s) agree between the cli and mcp drivers'. This is a 13-11 regression; the prior hardcoded not_measured cell could not lie this way."
    artifacts:
      - path: src/kcs_core/eval.py
        issue: "_parity_row if table.get('match') -> measured_pass; parity_table docstring still says two empty lists agree"
      - path: src/kcs_core/ops.py
        issue: "op_eval_parity persists that table when both lists are present and empty"
      - path: tests/test_eval.py
        issue: "test_requirement_rows_run02_from_parity only covers a 2-step diverge then a 2-step agree"
    missing:
      - "Do not persist a comparison that compared nothing"
      - "n_steps <= 0 must print not_measured, never measured_pass"
      - "A named test that writes cli_steps.json/mcp_steps.json as [] and asserts the D-10 cell is not measured_pass"
advisory:
  - finding: "None — new-scope findings that were reproduced (CR-03, remaining CR-01) are in gaps, not advisory."
    category: other
    reason: "Re-verification evidence gate: blockers with a named reproduction stay blocking."
    evidence_status: "reproduced this pass"
coincidental_reliance_items:
  - truth: "Scorer formulas (exactness, coverage, simultaneous thresholds, extractor_original, Decimal strings) hold on synthetic gold"
    reason: fixture-only
    harden: "The 13-08 tests moved the coincidence from evidence_id==f-N to gold page==\"1\". Add a designate-style gold row with page empty beside a {sha[:8]}-p1-1 proposal, and a real propose_grid cell locator (no source) from a non-hold-out path."
---

# Phase 13: Independent Acceptance and AGY E2E Verification Report

**Phase Goal:** Kỹ sư nhận báo cáo chất lượng PDF đo được trên bộ hold-out độc lập đã khóa trước khi đánh giá (hoặc tuyên bố trung thực `accuracy_not_demonstrated` khi thiếu mẫu), kiểm chứng đầu ra OFFICIAL trên bộ nghiệm thu đã duyệt, và hoàn thành luồng đầy đủ trong AGY thật với CLI/MCP cùng lõi, cùng số.

**Verified:** 2026-09-20T09:54:30Z
**Status:** gaps_found
**Re-verification:** Yes — after gap-closure plans 13-08..13-11

## Reading applied

Same as the prior pass: **`roadmap-sc-not-complete`**, not "honest-negative equals phase pass".

1. The goal parenthetical requires an honest `accuracy_not_demonstrated` when samples are missing. That is a required *label*, not a substitute for completing EVAL-01.
2. Success Criterion 1 says missing samples mean EVAL-01 and Phase 13 are **not complete**, and recording a waiting status must not be treated as passing.
3. Success Criterion 2 says not-measured or below-threshold means EVAL-02 and Phase 13 are **not complete**.
4. Success Criterion 3 has no honest-negative OR.

Applied:

- Do **not** upgrade `not_measured` / `accuracy_not_demonstrated` / `still-blocked` / `pending_host_evidence` into a pass because `kcs_core.eval` exists or because 13-08/13-11 tests are green.
- Do **not** fail a *mechanism* truth that was written to accept `none` (catalog stays `accuracy_not_demonstrated`; missing scan is a named gap). Those truths are about honesty of the pending path.
- Do **fail** the ROADMAP success criteria that claim EVAL-01/02/03 and the AGY E2E are complete. Phase 13 is not complete.
- Do **not** treat 13-08 SUMMARY `requirements-completed: [EVAL-02]` as evidence. REQUIREMENTS.md still has EVAL-02 Pending.

## Requirement IDs (honest)

| ID | Genuinely met? | Why |
|----|----------------|-----|
| EVAL-01 | No | Second D-01 is still `none`. Honest `accuracy_not_demonstrated`. SC1 forbids treating that as done. |
| EVAL-02 | No | `not_measured`. CR-02 (label raw) is fixed. CR-01 matching is still dead on designate-seeded gold. Code that would have measured is not a measurement. |
| EVAL-03 | No | Engineer `still-blocked`. `not_measured`. No culvert run. SC3 has no escape. |
| AGY-02 | No | `pending_host_evidence`. Throwaway `cancel` observed; vector walk, scan walk, screenshots, case-level parity, live host tool count are not. Stdio tests were not cited as AGY-02 evidence (correct). |
| RUN-02 | Yes, at the shared-ops contract | CLI `kcs eval` and MCP `eval_*` wrap the same `kcs_core.ops` functions. `test_parity_eval_catalog` passed. No nested MCP client in `src/kcs_mcp`. No second numeric kernel. The D-10 RUN-02 *cell* can now fabricate `measured_pass` on empty lists (CR-03); that is a reporting defect, not a second kernel. |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Locked independent hold-out catalog with protocol before final eval; missing samples mean EVAL-01 and Phase 13 are not complete (`accuracy_not_demonstrated` is not a pass) | FAILED | 13-09 D-01 resume `done none`. Live `runs/20260920-153650-eval-13-09-no-holdout/eval/catalog.json` sha256 `f9268c12ef747f97705394d10318414e755c3e671bd799a295ad3c012313f834`, `sources: []`, `status: accuracy_not_demonstrated`. HOLD-OUT-PLAN.md unchanged. |
| 2 | Measured pre-edit report meets exactness ≥98% vector / ≥95% scan and coverage ≥80% / ≥70%; not-measured or below-threshold means EVAL-02 and Phase 13 are not complete | FAILED | No `scores.json`. Live report EVAL-02 cell `not_measured`. CR-01 still reproduced on designate-blank-page gold (below). |
| 3 | OFFICIAL outputs on the approved set: 0 critical wrong, 0 fabricated, 0 unresolved critical, 100% post-round match | FAILED | Engineer `still-blocked`. `runs/*/culvert/` count 0. `unresolved_critical(..., None)` → `not_measured`. |
| 4 | Real AGY full path for vector AND scan with host log, screenshots, CLI parity | FAILED | 13-11 tokens `this_session_vector: no_vector_run`, `this_session_scan: no_independent_scan`. `evidence/screenshots/{vector,scan}/` are `.gitkeep` only. `no_parity_table`. |
| 5 | Same data through CLI or MCP yields the same Decimal strings, errors, and checkpoints from `kcs_core`; AGY only orchestrates; no nested MCP | VERIFIED | `_cmd_eval` and MCP `eval_*` call `op_eval_*`. `test_parity_eval_catalog` passed. No `ClientSession`/`stdio_client` under `src/kcs_mcp`. |
| 6 | Empty catalog reports `accuracy_not_demonstrated` and envelope `paused`, never `ok` | VERIFIED | Live catalog run exit 2 / `paused`. `test_catalog_unlocked_accuracy_not_demonstrated` still in the passing named set. |
| 7 | D-10 report opens with EVAL-01..RUN-02 using the closed label set; a waiting label is not a pass | FAILED | Live 13-09 `report.md` is still honest (`accuracy_not_demonstrated` / `not_measured`). Regression in the new derivation: `parity_table([], [])` → `match: true, n_steps: 0` → `_parity_row` prints RUN-02 `measured_pass` with evidence `0 step(s) agree`. Reproduced this pass (CR-03). AGY-02 derivation itself never promotes an extract to `measured_pass` (WR-01 closed). |
| 8 | Gold sheet is a new xlsx with empty value/unit/component/notes; no extractor reading is written | VERIFIED | `write_gold_sheet` appends `"","","",""`. `test_gold_sheet_empty_answers` passed. 13-09 did not write a sheet because D-01 was `none`. |
| 9 | `lock_catalog` hashes sources+sha256, regions/fields, matching/extractor/config versions, reviewer, gold; refuses without recheck; empty answers block; moved bytes fail closed | VERIFIED | `test_catalog_lock_hash_covers_identity`, `test_catalog_lock_requires_recheck_and_filled_gold`, `test_catalog_source_moved_locks` passed. |
| 10 | Zero denominator is `cannot_score` with JSON-null ratios, envelope paused, never 100% | VERIFIED | `test_cannot_score_zero_denominator` passed (prior named set). `_measure` still sets `cannot_score` when a ratio is None. |
| 11 | Scorer matches real extractor `evidence_id` values one-to-one against locked gold | FAILED | 13-08 added `_match_by_source_page` and tests that plant `page: "1"`. Designate gold still has `page: None` (`_seed_region`). Reproduction: gold `f-1` page blank vs proposal `bd794933-p1-1` → `extra_proposal`, exactness `0`, coverage `0`. Sourceless grid cells are kept (`_reading_is_holdout`: `not source or source in holdout`) and become `extra_proposal`. |
| 12 | A correct non-numeric label can score `exact` (judge `extractor_original.raw`, not snapshot `value`) | VERIFIED | `_judged_text` uses snapshot raw unless both gold and snapshot value parse as Decimal. `test_score_label_raw_exact_for_non_numeric` passed. |
| 13 | `unresolved_critical` is `official_blockers` empty AND current `culvert_release` AND existing `verify_reference`; no closed reference stays `not_measured`/`preparing`, never a totals-only pass | VERIFIED | Live EVAL-03 cell `not_measured`. `test_unresolved_predicate_matches_release_gate` collected in the passing 13-04 set previously; 13-10 quotes the no-export-id payload with `ok: false`. |
| 14 | `extract_host_log` opens the AGY sqlite read-only, pulls `call_mcp_tool` rows, labels `printable_string_not_schema_stable`, never writes the DB | VERIFIED | Re-extract of `5d380689-….db`: db sha256 unchanged; `extraction_kind` unchanged; 15 rows; 2 envelopes now found under apply-scan (were 0). Committed `AGY-host-log-5d380689.json` is still the old all-null extract (sha256 `18c97e1632d2d4920d4937d596b65b709b6c5e76a362badfb23040ec39c3b2aa`, 15 rows, 15 `envelope: null`) — 13-11 quoted that artefact rather than silently rewriting it. WR-07 remains: `_first_status_object` accepts any `status` key (see anti-patterns). |
| 15 | MCP elicitation accept becomes `human_evidence` mechanism elicitation; decline/cancel stay `agent_param`; `official_provenance` / `validate_human_evidence` not loosened; `eval_lock` does not take a caller-typed evidence blob | VERIFIED | `eval_lock(run, reviewer, ctx)` still only passes `_elicited_evidence`. `test_elicitation_cancel_is_not_accept` and `test_elicitation_accept_without_round_trip_is_refused` passed. |
| 16 | Engineer names independent hold-out paths or explicitly none; KM122 is never hold-out | VERIFIED | `D-01-sources.md` records `none` for 13-09 (13-06 `none` kept as history). Catalog `sources` is `[]`. KM122 labeled development on the eval run and was not designated. |
| 17 | Missing scan is a named gap and does not stall or cover via vector; a raster twin or PNG render is not the scan case | VERIFIED | `AGY-scan.md` token `this_session_scan: no_independent_scan`. OCR ready (`vie`/`eng`). No PNG promoted. Vector pack not rewritten as scan coverage. |
| 18 | After AGY MCP reload, live tool count is recorded against `INTEGRATE_TOOLS` | FAILED | Filesystem CLI cache is 84 json files, all mtime `2026-09-20 16:17`, `len(INTEGRATE_TOOLS)==84`. Evidence file still records `live_host_tool_count: not_observed`. The truth asked for the live host count, not the cache directory. |
| 19 | A throwaway elicitation records the host's real accept, cancel, or error | VERIFIED | `runs/20260909-162008-agy-01-tracer/host_probe.json` exists: `elicitation: cancel`, `at: 2026-09-20T16:19:21.907567+07:00`, `client.declared_by_client: true`. This is not a business approve. |
| 20 | Vector E2E is its own AGY run with host_log, real screenshots at discover/wait/reject-edit/approve/output, and a step-by-step CLI parity table | FAILED | `this_session_vector: no_vector_run`. Screenshots dir `.gitkeep` only. `no_parity_table`. |
| 21 | Scorer formulas (exactness, coverage, simultaneous AND thresholds, `extractor_original`, Decimal strings) on synthetic gold | VERIFIED (coincidental-reliance) | Named score tests passed. They still plant gold `page: "1"` and (for the hold-out ignore test) `source` on the cell locator. Production designate gold has blank page; real grid cells have no `source`. See `coincidental_reliance_items`. |

**Score:** 13/21 truths verified (0 present, behavior-unverified)

### CR-01 / CR-03 / WR-07 reproduction (this pass)

CR-01 designate-blank-page (gold `f-1` page empty, proposal `{sha[:8]}-p1-1`, label C30):

```
overall below_threshold
exactness 0 coverage 0
records [('bd794933-p1-1', None, 'extra_proposal', False)]
```

CR-01 sourceless grid cell (real `propose_grid` locator `{space, page, bbox}`, grid.source = KM122 development, vector gold present):

```
records [('vector', '14bcd090-p1-1', 'f-1', None, 'label'),
         ('scan', 'g-km122:c0', None, 'extra_proposal', 'table')]
kept_grid_cell True
```

The gold-empty scan group does not vote overall (`scored_groups` filter) — that 13-08 piece holds — but the unattributable cell is still scored. If the locked set had scan gold, this cell would enter the scan exactness denominator.

CR-03 empty parity:

```
parity_table([], []) -> match True, n_steps 0
requirement_rows RUN-02 -> status measured_pass
evidence: 'run/eval/parity.json: 0 step(s) agree between the cli and mcp drivers'
```

WR-07 first status object:

```
objects = [call, args-blob, {status: locked, version: v}, {status: ok, errors, checkpoints}]
_first_status_object(..., 1) -> {status: locked, version: v}   # catalogue, not envelope
```

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/eval.py` | Catalog, gold, lock, score, report, host log, parity | VERIFIED (exists, substantive, wired) | Matching/D-10 RUN-02 cell still wrong on real/empty data; not a stub. |
| `src/kcs_core/ops.py` | `op_eval_*` | VERIFIED | `op_eval_parity` now persists `parity.json`. |
| `src/kcs_cli/main.py` | `kcs eval` group | VERIFIED | `_cmd_eval` wraps ops. |
| `src/kcs_mcp/server.py` | eval tools + `_elicited_evidence` | VERIFIED | `eval_lock` is async with `ctx` only. |
| `src/kcs_core/profile.py` | `validate_human_evidence` | VERIFIED | Guard not loosened. |
| `tests/test_eval.py` | Named EVAL tests | VERIFIED | Substantive; page-on-gold fixture hides remaining CR-01. |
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

**Artifacts:** implementation files exist and are wired; host-evidence artefacts are honest gaps, not stubs pretending to be passes. 13-08 SUMMARY claiming EVAL-02 complete is a SUMMARY overclaim, contradicted by REQUIREMENTS.md and the live report.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/kcs_mcp/server.py` | `src/kcs_core/ops.py` | `eval_*` wrap `op_eval_*` only | WIRED | Including `eval_parity` → `op_eval_parity`. |
| `src/kcs_core/ops.py` | `src/kcs_core/eval.py` | paused envelope on `accuracy_not_demonstrated` | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/pdfimg.py` | `require_run_artifact` | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/run.py` | `sha256_file` on designate | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/profile.py` | `summary_hash` / `validate_human_evidence` | WIRED | |
| `src/kcs_core/ops.py` | `src/kcs_core/eval.py` | `op_eval_lock` → ingest → recheck → lock | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/culvert.py` | `load_proposal` / `extractor_original` | WIRED | Match key still fails on designate-blank page (gap 2). |
| `src/kcs_mcp/server.py` | `src/kcs_core/profile.py` | `_elicited_evidence` → `official_provenance` | WIRED | |
| `requirement_rows` | `host_log.json` / `parity.json` | `_host_log_row` / `_parity_row` | WIRED | AGY-02 never `measured_pass`. RUN-02 empty match is a false pass (gap 5). |
| `write_report` | `write_region_image` | D-12 region PNGs | NOT_WIRED | Helper exists (`eval.py:1993`); `write_report` never calls it. Carried WINDOWS #18. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `catalog.json` (13-09 run) | `sources`, `status` | `prepare_catalog` with no designate | Honest empty list + `accuracy_not_demonstrated` | FLOWING (empty-by-design) |
| `report.md` EVAL-01 cell | D-10 Status | `catalog.status` | Yes | FLOWING |
| `report.md` EVAL-02 cell | D-10 Status | `scores.json` if present | Absent → `not_measured` | FLOWING |
| `report.md` EVAL-03 cell | D-10 Status | `unresolved_critical` | No export → `not_measured` | FLOWING |
| `report.md` AGY-02 | D-10 Status | `host_log.json` existence | Present → `pending_host_evidence`, never `measured_pass` | FLOWING |
| `report.md` RUN-02 | D-10 Status | `parity.json` `match` | Empty lists → fabricated `measured_pass` | FLOWING into a lie when n_steps=0 |
| `score()` readings | match key | source+page after field_id | Blank gold page → no match | DISCONNECTED on designate path |
| `_judged_text` | judged text | snapshot raw, or value if both numeric | C30 exact when matched | FLOWING (CR-02) |
| `_grid_readings` | cell locator.source | not copied from grid | Sourceless cells kept as hold-out | DISCONNECTED from grid.source |
| `AGY-host-log-5d380689.json` `envelope` | MCP reply | committed 13-07 extract | All null | HOLLOW (stale extract; apply-scan finds 2/15 on re-run) |
| Gold answers | `value` | engineer sheet | Never prefilled from extractor | FLOWING when used; unused (`none`) |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Real-id + C30 label + hold-out filter + gold-empty groups | `pytest tests/test_eval.py -k "test_score_matches_real_extractor_id or test_score_label_raw_exact_for_non_numeric or test_score_ignores_non_holdout_sources or test_score_groups_without_gold_do_not_vote"` | 4 passed | PASS (fixture plants page) |
| RUN-02 / AGY-02 derivation + forward scan | `pytest … -k "test_requirement_rows_run02_from_parity or test_host_log_scans_forward_for_status or test_requirement_rows_agy_from_host_log"` | passed in the 10-test batch | PASS (does not cover n_steps=0) |
| Empty catalog / zero denom / lock / gold sheet | named tests as listed | 4 lock/gold passed; catalog_unlocked and cannot_score in prior batch | PASS |
| CLI/MCP eval catalog parity | `pytest tests/test_kcs_mcp.py -k parity_eval_catalog` | 1 passed | PASS |
| Elicitation cancel / unbacked claim | `pytest tests/test_kcs_mcp.py -k "elicitation_cancel_is_not_accept or elicitation_accept_without_round_trip"` | 2 passed | PASS |
| CR-01 designate blank page | throwaway `score()` | extra_proposal, exactness 0 | FAIL (instrument) |
| CR-03 empty parity D-10 cell | throwaway `parity_table([], [])` + `requirement_rows` | `measured_pass` | FAIL (instrument) |
| WR-07 catalogue-shaped status | throwaway `_first_status_object` | returns `{status: locked}` | FAIL (extract quality) |
| 13-09 catalog bytes | sha256 of live `catalog.json` | `f9268c12…313f834` | PASS (matches evidence) |
| 13-09 report bytes | sha256 of live `report.md` | `cbc1681a…0ad1` | PASS (matches evidence) |
| Host-log committed extract | sha256 + n_rows | `18c97e16…c3b2aa`, 15 rows, 15 null envelopes | PASS (matches 13-11 prose; 13-07 said 16, file is 15) |
| MCP CLI cache | count + mtime | 84 files, all `2026-09-20 16:17` | PASS (filesystem) |
| host_probe.json | read | `cancel` at 2026-09-20T16:19:21+07:00 | PASS |
| Apply-scan re-extract | `extract_host_log` on real db | db unchanged; 2/15 envelopes found | PASS (read-only + partial envelopes) |
| Full suite | not re-run | — | SKIP (named tests + reproductions) |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | — | No `scripts/*/tests/probe-*.sh`; PLAN/SUMMARY do not declare probes | SKIPPED |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| EVAL-01 | 13-01, 13-02, 13-04, 13-06, 13-09 | Locked independent hold-out + protocol, or honest `accuracy_not_demonstrated` without marking achieved | BLOCKED | Honest label present; locked set absent. REQUIREMENTS.md Pending. |
| EVAL-02 | 13-03, 13-04, 13-06, 13-08, 13-09 | Measured pre-edit exactness/coverage on that hold-out | BLOCKED | `not_measured` plus remaining CR-01. 13-08 SUMMARY `requirements-completed: [EVAL-02]` is false. |
| EVAL-03 | 13-04, 13-07, 13-10 | OFFICIAL vs approved reference | BLOCKED | `still-blocked` / `not_measured`. |
| AGY-02 | 13-04, 13-05, 13-07, 13-11 | Real AGY vector AND scan E2E | BLOCKED | Named host gaps. Elicitation throwaway observed; not the E2E. |
| RUN-02 | 13-01, 13-04, 13-05, 13-07, 13-11 | CLI and MCP share `kcs_core` ops | SATISFIED | Shared ops + passing in-process parity. D-10 empty-parity cell is a separate reporting gap. |

**Orphaned requirements:** none. REQUIREMENTS.md maps exactly these five IDs to Phase 13.

**Coverage:** 1/5 requirements satisfied (RUN-02 shared-ops only).

### Decision Coverage

All 16 trackable CONTEXT.md decisions are honored by shipped artifacts (`gsd_run query check.decision-coverage-verify`). Non-blocking. Honoring D-01/D-10 *as pending labels* is not the same as closing EVAL-01/02. D-15 `apply-scan` is in source and in `evidence/D-15-envelope.md`.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_eval.py` | EVAL-01, EVAL-02, EVAL-03, AGY-02, RUN-02 | listed names active | 0 | no | value on synthetic fixtures | INSUFFICIENT for designate matching (gold `page: "1"`) and for empty-parity D-10 |
| `tests/test_kcs_mcp.py` | RUN-02, AGY-02 elicitation | eval/elicitation names active | 0 | no | behavioral parity + provenance | OK for shared-ops and guard |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 2 — `test_thresholds_simultaneous_and` is still tautological (WR-06); `test_requirement_rows_run02_from_parity` never asserts n_steps=0 is not `measured_pass`.

The green 13-08 tests do **not** prove EVAL-02 on the designate → extract path.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/eval.py` | 476-497, 1232-1253 | Gold page blank; matcher requires page | Blocker | Designate path still extras-and-zero (remaining CR-01). File modified since prior `verified:` — in-contract regression/carried gap. |
| `src/kcs_core/eval.py` | 1023-1029, 1047-1072 | Sourceless grid cells treated as hold-out | Blocker | Real `propose_grid` cells have no `source` on the locator (`culvert.py:1154`). Carried CR-01. |
| `src/kcs_core/eval.py` | 376-412, 1882-1924 | Empty parity → RUN-02 `measured_pass` | Blocker | CR-03, reproduced. 13-11 regression. |
| `src/kcs_core/eval.py` | 1760-1771 | `_first_status_object` any `status` key | Warning | WR-07, reproduced. Corrupts extract; AGY-02 still cannot `measured_pass` from it. |
| `src/kcs_core/eval.py` | 2052-2058 | `EVIDENCE_ARTEFACTS` omits `parity.json` | Warning | WR-08. D-07 hash list does not include the RUN-02 authority file. |
| `src/kcs_core/eval.py` | 1993 vs 2252 | `write_region_image` unused | Warning | WINDOWS #18, still. |
| `src/kcs_core/eval.py` | 459-467 | `_text` uses `repr(float)` | Warning | WR-03, carried. |
| `src/kcs_core/eval.py` | 1801 | sqlite URI unquoted | Warning | WR-04, carried. |
| `tests/test_eval.py` | 568-585, 1230 | Tautological AND; planted gold page | Warning | WR-06; hides CR-01. |
| `src/kcs_core/eval.py` / `ops.py` / `test_eval.py` | — | TBD/FIXME/XXX | none | Debt-marker gate clean |

Human-evidence guard: **not loosened**. MCP `eval_lock` has no caller-typed evidence argument.

### Advisory (New Scope, Unevidenced)

None. Findings with a named reproduction are in `gaps` or in Anti-Patterns, not advisory.

### Human Verification Required

Status is `gaps_found`, so these do not flip the verdict to `human_needed`. They remain the host work after the code gaps are closed. Harvested from 13-09/13-10/13-11 `<human-check>` blocks and still open:

1. Name independent vector and real-scan hold-out paths, or keep `none` (D-01). Current answer is `none`.
2. Name a closed-and-released culvert run, or keep `still-blocked` (EVAL-03). Current answer is `still-blocked`.
3. Record the live host-UI tool count after `/mcp reload` as an integer.
4. Drive the vector path in AGY with S1–S5 host screenshots and a same-run CLI parity table.
5. Name a real clear-scan document (or keep `none`) and run the second case; do not use a PNG render.

### Gaps Summary

Phase 13 still has an honest pending machine, and 13-08..13-11 used it without fabricating samples, a reference, or screenshots. That is not the same as achieving the phase.

**EVAL-01 / EVAL-02 / EVAL-03 / AGY-02 are not met.** RUN-02's shared-core contract is met in code and tests. The D-10 RUN-02 *cell* is a new liar on empty lists.

What 13-08..13-11 actually closed:

- CR-02 (label raw vs snapshot value).
- A throwaway host `cancel` on 2026-09-20.
- Honest 84-tool cache count (the 58 figure is gone).
- WR-01 AGY-02 derivation (`pending_host_evidence`, never `measured_pass` from an extract).
- D-15 apply-scan (2/15 envelopes on a real re-extract; committed evidence file left as the old all-null extract).

What they did not close, and one thing they opened:

- No hold-out, no score, no OFFICIAL set, no vector/scan AGY walk.
- Scorer still cannot match designate gold (blank page) to a real extractor id. Tests hide this by planting `page: "1"`.
- Empty `parity.json` is RUN-02 `measured_pass`. That did not exist when the cell was hardcoded `not_measured`.

No later v1.1 phase addresses these items (Phase 13 is last). Nothing is deferred.

Do not treat `accuracy_not_demonstrated` / `not_measured` / `still-blocked` / `pending_host_evidence` as goal achievement. Do not treat those labels as an implementation failure either: D-01=`none` and EVAL-03=`still-blocked` are the engineer's recorded answers, and the code honors them. The phase is **honest and incomplete**.

---

## Verification Metadata

**Verification approach:** Re-verification of the prior 21 must-haves. Failed items fully re-checked in code and by reproduction. Passed items regression-checked (existence, named tests, live 13-09 artefacts).
**Must-haves source:** Prior 13-VERIFICATION.md Observable Truths (ROADMAP SC + 13-01..13-07 mechanism truths). 13-08..13-11 must-haves mapped onto those plus CR-03 as a regression of truth 7.
**Automated checks:** 13 passed, 8 failed (including three instrument reproductions)
**Human checks remaining:** AGY host session and sample/reference naming (blocked by gaps)
**Decision coverage:** 16/16 honored (non-blocking)
**Prohibitions:** judgment-tier; LLM-judge non-authoritative. Observed held: no KM122-as-hold-out, no gold prefill, no screenshot reconstruction, no unit-test-as-AGY-02, no nested MCP, guard not relaxed, waiting EVAL-01 label not treated as Complete in REQUIREMENTS.md. Human review recommended; not a silent pass. CR-03 is the exception: the new RUN-02 cell *can* treat a waiting comparison as a pass.

---
_Verified: 2026-09-20T09:54:30Z_
_Verifier: Claude (gsd-verifier)_
