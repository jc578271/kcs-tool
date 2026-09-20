---
phase: 13-independent-acceptance-and-agy-e2e
verified: 2026-09-20T02:51:11Z
status: gaps_found
score: 12/21 must-haves verified
covered_files:
  - .planning/REQUIREMENTS.md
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
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-host-log-5d380689.json
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md
  - .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md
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
covered_digest: "v1:sha256:4d386a1a293fcc8ee2cd861a66d40d5f0acf3c3c01fe06a5f488006caa8ade31"
behavior_unverified: 0
overrides_applied: 0
reading_applied: "roadmap-sc-not-complete"
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
gaps:
  - truth: "EVAL-01 complete: locked independent hold-out with protocol (file/hash, regions/fields, matching rules, answers, extractor/config version, reviewer) before final scoring"
    status: failed
    reason: "Engineer named none. Catalog status is accuracy_not_demonstrated with sources []. ROADMAP SC1 says missing samples mean EVAL-01 and Phase 13 are not complete; recording the waiting label is not a pass. The honest-negative mechanism works; the requirement is not met."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/D-01-sources.md
        issue: "verbatim resume is `done none`; no independent vector or real-scan path named"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-01-catalog.md
        issue: "catalog.sources [], status accuracy_not_demonstrated, no lock, no gold"
      - path: .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md
        issue: "still the standing authority: no independent hold-out in this repo and nothing is locked as hold-out"
    missing:
      - "Engineer-named independent vector and real-scan documents (KM122 stays development)"
      - "designate_sources, blank gold fill from source, D-04 recheck, lock_catalog"
  - truth: "EVAL-02 complete: measured pre-edit report meeting exactness >=98% vector / >=95% scan and coverage >=80% / >=70% on the locked hold-out"
    status: failed
    reason: "Nothing was scored (not_measured, no scores.json). Independently, score() is not a working instrument on real extractor artefacts: designate seeds f-N while culvert ids are {sha[:8]}-p{page}-{n}, and label comparison uses snapshot value (None for non-numeric) instead of raw. Do not treat the scorer's existence as a measured pass."
    artifacts:
      - path: src/kcs_core/eval.py
        issue: "CR-01 score() reads every run proposal and matches evidence_id==field_id; CR-02 _mismatch_class compares gold to reading['reading']['value']"
      - path: src/kcs_core/culvert.py
        issue: "evidence_id = f'{sha[:8]}-p{page}-{n}'; _decimal_str returns None for labels so snapshot value is None"
      - path: tests/test_eval.py
        issue: "_locked_score_run plants evidence_id equal to f-1/f-2, which hides CR-01 from the suite"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md
        issue: "EVAL-02 cell is not_measured; measured_pass is not claimed"
    missing:
      - "Restrict readings to designated hold-out sources; match by source+page+locator or seed field_id from extractor evidence_id"
      - "Judge snapshot raw (and value only when both sides are numeric) so a correct label can be exact"
      - "A locked independent hold-out, then a real score artefact that meets the simultaneous thresholds"
  - truth: "EVAL-03 complete: OFFICIAL outputs on the approved acceptance set have 0 critical errors, 0 fabricated data, 0 unresolved critical issues, and 100% post-round line/formula/total match"
    status: failed
    reason: "No culvert run, no closed reference.json, no staged export, CARRY-04 unresolved. unresolved_critical correctly returns not_measured. ROADMAP SC3 has no honest-negative OR; not_measured is the right label and does not complete EVAL-03."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md
        issue: "section 6 records EVAL-03 not_measured; verify_reference was not called because there is no closed set"
      - path: src/kcs_core/eval.py
        issue: "unresolved_critical is wired to existing gates; there is no OFFICIAL set for it to pass"
    missing:
      - "A closed culvert reference (CARRY-04 decisions) and a current culvert_release over a staged export set"
      - "Line-level verify_reference plus empty official_blockers, not a totals-only match"
  - truth: "AGY-02 complete: real-AGY full path for PDF vector AND clear-scan with host log, screenshots, and CLI parity; unit tests or stdio MCP are not enough"
    status: failed
    reason: "No live AGY session was driven. Named gaps: stale MCP cache (58 vs 84, live host count not observed), elicitation_not_observed, no_vector_run, no_independent_scan, screenshots empty, no case-level parity table. extract_host_log on a real store returns envelope null (WINDOWS #23), so it cannot feed D-08. A Phase 08 earthwork tracer extract is not vector coverage."
    artifacts:
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md
        issue: "cache stale 58/84; elicitation_not_observed; live host tool count not obtained"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md
        issue: "no_vector_run; S1-S5 named gaps; no_parity_table"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md
        issue: "gap token no_independent_scan; OCR is ready, the document is missing"
      - path: .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-host-log-5d380689.json
        issue: "16 rows, every envelope null; session is Phase 08 tracer not Phase 13 vector"
      - path: src/kcs_core/eval.py
        issue: "extract_host_log inspects objects[position+1] only; real AGY payloads insert re-encoded Arguments in between"
    missing:
      - "AGY /mcp reload with the live tool count the host shows (84 vs INTEGRATE_TOOLS)"
      - "One throwaway host_probe with the host action recorded as accept, cancel, or error"
      - "Vector run in AGY: source to reject/edit to approve to takeoff to Excel/PDF+audit, with S1-S5 screenshots and a same-run CLI/MCP parity table"
      - "Independent real-scan second run (not a raster twin or PNG render)"
      - "Host-log envelope scan that finds the next object with a status key (D-15 before src change)"
coincidental_reliance_items:
  - truth: "Scorer formulas (exactness, coverage, simultaneous thresholds, extractor_original, Decimal strings) hold on synthetic gold"
    reason: fixture-only
    harden: "Do not plant evidence_id equal to designate f-N. Add a test whose proposals use {sha[:8]}-p{page}-{n} and a non-numeric label gold, and assert match plus exact. Production matching must not depend on the test fixture's identity."
---

# Phase 13: Independent Acceptance and AGY E2E Verification Report

**Phase Goal:** Kỹ sư nhận báo cáo chất lượng PDF đo được trên bộ hold-out độc lập đã khóa trước khi đánh giá (hoặc tuyên bố trung thực `accuracy_not_demonstrated` khi thiếu mẫu), kiểm chứng đầu ra OFFICIAL trên bộ nghiệm thu đã duyệt, và hoàn thành luồng đầy đủ trong AGY thật với CLI/MCP cùng lõi, cùng số.

**Verified:** 2026-09-20T02:51:11Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Reading applied

Two texts in ROADMAP.md can be read against each other. This report uses **`roadmap-sc-not-complete`**, not "honest-negative equals phase pass".

1. The **goal** parenthetical requires an honest `accuracy_not_demonstrated` when samples are missing. That is a required *label*, not a substitute for completing EVAL-01.
2. **Success Criterion 1** says missing samples or invalid denominators mean EVAL-01 and Phase 13 are **not complete**, and recording a waiting status must not be treated as passing.
3. **Success Criterion 2** says not-measured or below-threshold means EVAL-02 and Phase 13 are **not complete**.

Applied:

- Do **not** upgrade `not_measured` / `accuracy_not_demonstrated` into a pass because `kcs_core.eval` exists.
- Do **not** fail a *mechanism* truth that was written to accept `none` (13-06: catalog stays `accuracy_not_demonstrated`; 13-07: missing scan is a named gap). Those truths are about honesty of the pending path.
- Do **fail** the five ROADMAP success criteria that claim EVAL-01/02/03 and the AGY E2E are complete. Phase 13 is not complete.

## Requirement IDs (honest)

| ID | Genuinely met? | Why |
|----|----------------|-----|
| EVAL-01 | No | No locked independent hold-out. Honest `accuracy_not_demonstrated` is recorded. SC1 forbids treating that as done. |
| EVAL-02 | No | `not_measured`. Also the scorer cannot score a real extractor run (CR-01, CR-02). Code that would have measured is not a measurement. |
| EVAL-03 | No | `not_measured`. No culvert run, no closed reference, CARRY-04. SC3 has no "or not_measured" escape. |
| AGY-02 | No | `pending_host_evidence`. No live vector walk, no independent scan, no host screenshots, no case-level parity. Stdio tests were not cited as AGY-02 evidence (correct). |
| RUN-02 | Yes, at the shared-ops contract | CLI `kcs eval` and MCP `eval_*` wrap the same `kcs_core.ops` functions. In-process parity tests agree after `normalize_payload`. No nested MCP client in `kcs_mcp`. No second numeric kernel. 13-07's `pending_host_evidence` on RUN-02 is the missing *case-level* D-08 table, which is AGY-02 host evidence, not a second kernel. |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Locked independent hold-out catalog with protocol before final eval; missing samples mean EVAL-01 and Phase 13 are not complete (`accuracy_not_demonstrated` is not a pass) | FAILED | D-01 resume `done none`. `runs/20260920-090227-eval-13-06-no-holdout/eval/catalog.json` has `sources: []`, `status: accuracy_not_demonstrated`, sha256 `f9268c12…313f834` matching EVAL-01-catalog.md. HOLD-OUT-PLAN.md still says nothing is locked as hold-out. |
| 2 | Measured pre-edit report meets exactness ≥98% vector / ≥95% scan and coverage ≥80% / ≥70%; not-measured or below-threshold means EVAL-02 and Phase 13 are not complete | FAILED | No `scores.json` on the eval run. Report EVAL-02 cell is `not_measured`. Independently, CR-01/CR-02 make a future real score untrustworthy (reproduction below). |
| 3 | OFFICIAL outputs on the approved set: 0 critical wrong, 0 fabricated, 0 unresolved critical, 100% post-round match | FAILED | No `runs/*/culvert/`. `unresolved_critical` returns `not_measured` when no `culvert_release` export id exists. AGY-vector.md §6. |
| 4 | Real AGY full path for vector AND scan with host log, screenshots, CLI parity | FAILED | Named gaps `no_vector_run`, `no_independent_scan`, `elicitation_not_observed`, S1–S5 empty, `no_parity_table`. Host-log extract is Phase 08 earthwork, every `envelope` null. |
| 5 | Same data through CLI or MCP yields the same Decimal strings, errors, and checkpoints from `kcs_core`; AGY only orchestrates; no nested MCP | VERIFIED | `src/kcs_cli/main.py` `_cmd_eval` and `src/kcs_mcp/server.py` `eval_*` both call `op_eval_*`. `test_parity_eval_catalog` passed. `kcs_mcp/server.py` states no nested AutoCAD/Excel MCP; no `ClientSession`/`stdio_client` in `src/kcs_mcp`. |
| 6 | Empty catalog reports `accuracy_not_demonstrated` and envelope `paused`, never `ok` | VERIFIED | `op_eval_catalog` returns `paused` unless `catalog["status"] == "locked"`. Live run exit was 2. `test_catalog_unlocked_accuracy_not_demonstrated` passed. |
| 7 | D-10 report opens with EVAL-01..RUN-02 using the closed label set; a waiting label is not a pass | VERIFIED | Live `report.md` five-row table uses `accuracy_not_demonstrated` / `not_measured` only. Closing note forbids a blanket PASS. AGY-02/RUN-02 cells stay hardcoded `not_measured` even after a host-log extract (WR-01 / warning, not a false pass). |
| 8 | Gold sheet is a new xlsx with empty value/unit/component/notes; no extractor reading is written | VERIFIED | `write_gold_sheet` appends `"","","",""` for answer cells. `test_gold_sheet_empty_answers` passed. 13-06 did not write a sheet because D-01 was `none`. |
| 9 | `lock_catalog` hashes sources+sha256, regions/fields, matching/extractor/config versions, reviewer, gold; refuses without recheck; empty answers block; moved bytes fail closed | VERIFIED | `test_catalog_lock_hash_covers_identity`, `test_catalog_lock_requires_recheck_and_filled_gold`, `test_catalog_source_moved_locks` passed. |
| 10 | Zero denominator is `cannot_score` with JSON-null ratios, envelope paused, never 100% | VERIFIED | `test_cannot_score_zero_denominator` passed. `op_eval_score` envelopes non-`measured_pass` as `paused`. |
| 11 | Scorer matches real extractor `evidence_id` values one-to-one against locked gold | FAILED | CR-01 confirmed in source and reproduced: designate seeds `f-1`; culvert writes `{sha[:8]}-p{page}-{n}`; `score()` loaded `14bcd090-p1-1` as `extra_proposal`; exactness `0`, coverage `0`. |
| 12 | A correct non-numeric label can score `exact` (judge `extractor_original.raw`, not snapshot `value`) | FAILED | CR-02 confirmed and reproduced: gold `C30` vs snapshot `value=None` with `raw=C30` → `error_class=number`, `exact=False`. |
| 13 | `unresolved_critical` is `official_blockers` empty AND current `culvert_release` AND existing `verify_reference`; no closed reference stays `not_measured`/`preparing`, never a totals-only pass | VERIFIED | Implementation at `eval.py:1430-1524`. Live EVAL-03 cell is `not_measured`. `test_unresolved_predicate_matches_release_gate` passed. |
| 14 | `extract_host_log` opens the AGY sqlite read-only, pulls `call_mcp_tool` rows, labels `printable_string_not_schema_stable`, never writes the DB | VERIFIED | Tests passed (bytes unchanged). Real extract `AGY-host-log-5d380689.json` has `extraction_kind` and 16 rows. Envelope-null on real stores is WINDOWS #23, not a failure of this stated truth. |
| 15 | MCP elicitation accept becomes `human_evidence` mechanism elicitation; decline/cancel stay `agent_param`; `official_provenance` / `validate_human_evidence` not loosened; `eval_lock` does not take a caller-typed evidence blob | VERIFIED | Guard still requires mechanism elicitation + action accept + message_hash + at. MCP `eval_lock(run, reviewer, ctx)` only passes `_elicited_evidence`. `test_elicitation_cancel_is_not_accept` and `test_elicitation_accept_without_round_trip_is_refused` passed. |
| 16 | Engineer names independent hold-out paths or explicitly none; KM122 is never hold-out | VERIFIED | `D-01-sources.md` records `none`. Catalog `sources` is `[]`. KM122 is labeled development on the eval run and was not designated. |
| 17 | Missing scan is a named gap and does not stall or cover via vector; a raster twin or PNG render is not the scan case | VERIFIED | `AGY-scan.md` token `no_independent_scan`. Live `kcs ocr --status` vie+eng ready. No PNG promoted. Vector pack not rewritten as scan coverage. |
| 18 | After AGY MCP reload, live tool count is recorded against `INTEGRATE_TOOLS` | FAILED | File facts only: 58 cached schemas vs 84 `INTEGRATE_TOOLS`. Host live count after reload was not observed. WINDOWS #22 adjacent. |
| 19 | A throwaway elicitation records the host's real accept, cancel, or error | FAILED | Gap token `elicitation_not_observed`. 2026-09-09 `host_probe` cancel is quoted as history, not this plan's observation. WINDOWS #22. |
| 20 | Vector E2E is its own AGY run with host_log, real screenshots at discover/wait/reject-edit/approve/output, and a step-by-step CLI parity table | FAILED | `no_vector_run`, screenshots/vector holds `.gitkeep` only, `no_parity_table`. WINDOWS #21. |
| 21 | Scorer formulas (exactness, coverage, simultaneous AND thresholds, `extractor_original`, Decimal strings) on synthetic gold | VERIFIED (coincidental-reliance) | Named tests passed (`extractor_original_only`, `one_to_one_extra`, `cannot_score`). They plant `evidence_id` = `f-1`/`f-2` and numeric `value=raw`. Production path has neither. See `coincidental_reliance_items`. |

**Score:** 12/21 truths verified (0 present, behavior-unverified)

### CR-01 / CR-02 reproduction (this pass)

Command: a throwaway `uv run python` script calling `kcs_core.eval.score` on a locked catalog with gold `f-1` = `C30` and a proposal id `{sha[:8]}-p1-1`.

```
CR-01 real-id match:
  gold field_id: f-1
  proposal evidence_id: 14bcd090-p1-1
  overall status: below_threshold
  error_classes: ['extra_proposal']
  vector exactness: 0 coverage: 0

CR-02 matched-id label C30 vs value=None:
  records: [('f-1', 'f-1', 'number', False, 'C30', {'raw': 'C30', 'value': '', ...})]
```

13-REVIEW.md CR-01/CR-02 are confirmed against source. The suite does not see CR-01 because `_locked_score_run` writes `"evidence_id": "f-1"`.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `src/kcs_core/eval.py` | Catalog, gold, lock, score, report, host log, parity | VERIFIED (exists, substantive, wired) | ~2000 lines; ops/CLI/MCP import it. Scorer matching/label compare are wrong on real data (gap 2), not a stub. |
| `src/kcs_core/ops.py` | `op_eval_*` | VERIFIED | `op_eval_catalog` through `op_eval_parity` present; paused on honest negatives. |
| `src/kcs_cli/main.py` | `kcs eval` group | VERIFIED | `_cmd_eval` + `p_eval` mutually exclusive flags. |
| `src/kcs_mcp/server.py` | eval tools + `_elicited_evidence` | VERIFIED | Tools wrap ops; `eval_lock` is async with `ctx`. |
| `src/kcs_core/profile.py` | `validate_human_evidence` | VERIFIED | Guard not loosened (WINDOWS #20 records the extract, not a relax). |
| `tests/test_eval.py` | Named EVAL tests | VERIFIED | Substantive; identity fixture hides CR-01. |
| `tests/test_kcs_mcp.py` | INTEGRATE_TOOLS + elicitation + eval parity | VERIFIED | `eval_*` in INTEGRATE_TOOLS (84 names). |
| `evidence/D-01-sources.md` | Named paths or `none` | VERIFIED | Token `none`. |
| `evidence/EVAL-01-catalog.md` | Catalog status/hashes | VERIFIED | Matches live `catalog.json`. |
| `evidence/EVAL-02-report.md` | D-10 table | VERIFIED | Matches live `report.md` sha256 `658e8d12…32dd2`. |
| `evidence/AGY-vector.md` | Vector run id / named gap | VERIFIED as named-gap file | Does not provide a vector run. |
| `evidence/AGY-scan.md` | Scan run or named gap | VERIFIED as named-gap file | `no_independent_scan`. |
| `evidence/AGY-mcp-cache.md` | Live count vs INTEGRATE_TOOLS | PARTIAL | File facts present; live host count missing. |
| `evidence/AGY-host-log-5d380689.json` | Host extract | VERIFIED / HOLLOW for D-08 | Real extract; all envelopes null. |
| `evidence/screenshots/{vector,scan}/` | Host screenshots | MISSING content | `.gitkeep` only. |

**Artifacts:** implementation files exist and are wired; host-evidence artefacts are honest gaps, not stubs pretending to be passes.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| `src/kcs_mcp/server.py` | `src/kcs_core/ops.py` | `eval_*` wrap `op_eval_*` only | WIRED | e.g. `eval_catalog` → `ops.op_eval_catalog(run)` |
| `src/kcs_core/ops.py` | `src/kcs_core/eval.py` | paused envelope on `accuracy_not_demonstrated` | WIRED | `op_eval_catalog` `paused` unless locked |
| `src/kcs_core/eval.py` | `src/kcs_core/pdfimg.py` | `require_run_artifact` | WIRED | catalog/report/score paths |
| `src/kcs_core/eval.py` | `src/kcs_core/run.py` | `sha256_file` on designate | WIRED | `designate_sources` |
| `src/kcs_core/eval.py` | `src/kcs_core/profile.py` | `summary_hash` / `validate_human_evidence` | WIRED | lock identity + human-evidence guard |
| `src/kcs_core/ops.py` | `src/kcs_core/eval.py` | `op_eval_lock` → ingest → recheck → lock | WIRED | |
| `src/kcs_core/eval.py` | `src/kcs_core/culvert.py` | `load_proposal` / `extractor_original` | WIRED | score reads snapshots; match key is still wrong (gap 2) |
| `src/kcs_mcp/server.py` | `src/kcs_core/profile.py` | `_elicited_evidence` → `official_provenance` | WIRED | E2E approve tools pass observed block only |
| `evidence/EVAL-01-catalog.md` | `src/kcs_core/eval.py` | quotes catalog status, not PDF bytes | WIRED | hashes match live run |
| `evidence/AGY-vector.md` | `src/kcs_core/eval.py` | `extract_host_log` on a real store | PARTIAL | Extract ran; envelopes null so parity cannot consume it |
| `write_report` | `write_region_image` | D-12 region PNGs | NOT_WIRED | WINDOWS #18: helper exists and is tested; `write_report` never calls it |

**Wiring:** core CLI/MCP/eval links hold. Host-parity and region-image report links do not.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `catalog.json` (13-06 run) | `sources`, `status` | `prepare_catalog` with no designate | Honest empty list + `accuracy_not_demonstrated` | FLOWING (empty-by-design) |
| `report.md` EVAL-01 cell | D-10 Status | `catalog.status` via `requirement_rows` | Yes | FLOWING |
| `report.md` EVAL-02 cell | D-10 Status | `scores.json` if present | Absent → `not_measured` | FLOWING |
| `report.md` EVAL-03 cell | D-10 Status | `unresolved_critical` / `released_export_id` | No export → `not_measured` | FLOWING |
| `report.md` AGY-02 / RUN-02 | D-10 Status | hardcoded `not_measured` | Ignores `host_log.json` / parity | STATIC (WR-01) |
| `score()` readings | `evidence_id` | every `culvert/proposals/*.json` | Real extractor ids, unmatched to `f-N` gold | FLOWING into the wrong match key |
| `_mismatch_class` | judged text | `reading["reading"]["value"]` | `None` for labels | DISCONNECTED from `raw` |
| `AGY-host-log-5d380689.json` `envelope` | MCP reply | `objects[position+1]` | Always null on this store | DISCONNECTED |
| Gold answers | `value` | engineer sheet | Never prefilled from extractor | FLOWING when used; unused this phase (`none`) |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Empty catalog is not a pass | `pytest tests/test_eval.py -k catalog_unlocked` | passed | PASS |
| Zero denom `cannot_score` | `pytest tests/test_eval.py -k cannot_score_zero` | passed | PASS |
| Lock identity / recheck / source-moved | `pytest tests/test_eval.py -k "catalog_lock or gold_sheet_empty or catalog_source_moved"` | 7 passed (with related names) | PASS |
| CLI/MCP eval catalog parity | `pytest tests/test_kcs_mcp.py -k parity_eval_catalog` | passed | PASS |
| Cancel is not accept; unbacked claim refused | `pytest … -k "elicitation_cancel_is_not_accept or elicitation_accept_without_round_trip"` | passed | PASS |
| CR-01 real extractor id | throwaway `score()` with `{sha[:8]}-p1-1` | `extra_proposal`, exactness 0 | FAIL (instrument) |
| CR-02 label raw vs value | throwaway `score()` gold `C30` | `error_class=number` | FAIL (instrument) |
| 13-06 catalog bytes | sha256 of live `catalog.json` | `f9268c12ef747f97705394d10318414e755c3e671bd799a295ad3c012313f834` | PASS (matches evidence) |
| Full suite | not re-run (user: 570 passed) | — | SKIP (named tests + reproduction used instead) |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | — | No `scripts/*/tests/probe-*.sh`; PLAN/SUMMARY do not declare probes | SKIPPED |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| EVAL-01 | 13-01, 13-02, 13-04, 13-06 | Locked independent hold-out + protocol, or honest `accuracy_not_demonstrated` without marking achieved | BLOCKED | Honest label present; locked set absent. REQUIREMENTS.md still Pending. |
| EVAL-02 | 13-03, 13-04, 13-06 | Measured pre-edit exactness/coverage on that hold-out | BLOCKED | `not_measured` plus scorer CR-01/CR-02. |
| EVAL-03 | 13-04, 13-07 | OFFICIAL vs approved reference, 0 critical issues, 100% line match | BLOCKED | `not_measured`; no closed reference. |
| AGY-02 | 13-04, 13-05, 13-07 | Real AGY vector AND scan E2E with host evidence | BLOCKED | Named host gaps. Elicitation mapping is implemented, not observed. |
| RUN-02 | 13-01, 13-04, 13-05, 13-07 | CLI and MCP share `kcs_core` ops; same Decimal/errors/checkpoints | SATISFIED | Shared ops + passing in-process parity tests. Case-level AGY parity remains an AGY-02 gap. |

**Orphaned requirements:** none. REQUIREMENTS.md maps exactly these five IDs to Phase 13.

**Coverage:** 1/5 requirements satisfied (RUN-02 only).

### Decision Coverage

All 16 trackable CONTEXT.md decisions are honored by shipped artifacts (`gsd_run query check.decision-coverage-verify`). Non-blocking. Honoring D-01/D-10 *as pending labels* is not the same as closing EVAL-01/02.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_eval.py` | EVAL-01, EVAL-02, EVAL-03, AGY-02, RUN-02 | all listed names active | 0 | no | value on synthetic fixtures | INSUFFICIENT for real matching (fixture `evidence_id=f-N`) |
| `tests/test_kcs_mcp.py` | RUN-02, AGY-02 elicitation | eval/elicitation names active | 0 | no | behavioral parity + provenance | OK for shared-ops and guard |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 1 — `test_thresholds_simultaneous_and` is tautological and compares Decimal strings lexicographically (13-REVIEW WR-06). Warning, not a disabled-only blocker.

The green suite does **not** prove EVAL-02 on real extractor ids. Weigh 570 passed accordingly.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/kcs_core/eval.py` | 430-483, 900-912, 1080-1095, 1262-1329 | Scorer match key ≠ extractor id | Blocker | Real hold-out score is extras + zero coverage (CR-01) |
| `src/kcs_core/eval.py` | 1117-1118 | Compare gold to snapshot `value` | Blocker | Labels never `exact` (CR-02) |
| `src/kcs_core/eval.py` | 333-341 | AGY-02/RUN-02 D-10 cells hardcoded `not_measured` | Warning | WR-01; cannot print `pending_host_evidence` from a real extract |
| `src/kcs_core/eval.py` | 1787 vs write_report | `write_region_image` unused | Warning | WINDOWS #18 |
| `src/kcs_core/eval.py` | 1606-1630 | envelope = `position+1` only | Warning | WINDOWS #23; blocks D-08 on real stores |
| `src/kcs_core/eval.py` | 389-397 | `_text` uses `repr(float)` | Warning | WR-03 IEEE strings in gold |
| `tests/test_eval.py` | 448-467, 568-585 | Fixture identity; tautological AND | Warning | Hides CR-01; WR-06 |
| `src/kcs_core/eval.py` | — | TBD/FIXME/XXX | none | Debt-marker gate clean |

Human-evidence guard: **not loosened**. New Phase 13 callers of `human_evidence=` on MCP tools pass `_elicited_evidence` only. `eval_lock` has no caller-typed evidence argument.

### Human Verification Required

Status is `gaps_found`, so these do not flip the verdict to `human_needed`. They remain the host work after the code gaps are closed (13-06/13-07 blocking-human checkpoints were run; 13-07 produced named gaps instead of a session):

1. Reload kcs MCP in AGY and record the live tool count the host shows.
2. One throwaway `host_probe` with the real accept/cancel/error.
3. Drive the vector path in AGY with S1–S5 host screenshots and a same-run CLI parity table.
4. Name a real clear-scan document (or keep `none`) and run the second case; do not use a PNG render.

### Gaps Summary

Phase 13 shipped an honest pending machine and then used it. That is not the same as achieving the phase.

**EVAL-01 / EVAL-02 / EVAL-03 / AGY-02 are not met.** RUN-02's shared-core contract is met in code and tests.

The GOAL's "or `accuracy_not_demonstrated`" clause was followed as a **label**. ROADMAP SC1/SC2 say that label means the phase is **not complete**. This report does not convert that honesty into a pass.

Even if samples arrived tomorrow, EVAL-02 would still be blocked until CR-01 and CR-02 are fixed: `score()` is a scaffold on real extractor artefacts, and the suite cannot see that because it plants `f-1`/`f-2`.

AGY-02 cannot close from this checkout: stale 58-tool cache, no live elicitation, no vector run, no independent scan, envelope-null host log, empty screenshot dirs. 13-07 named those gaps instead of fabricating evidence — correct discipline, unmet requirement.

No later v1.1 phase addresses these items (Phase 13 is last). Nothing is deferred.

### Recommended Fix Plans

**13-08: Make the scorer a measurement instrument (CR-01, CR-02)**

1. Restrict `score()` readings to designated hold-out sources; match by source+page+locator (or seed `field_id` from extractor `evidence_id`).
2. Judge `extractor_original.raw`; use `value` only when both sides are numeric.
3. Add tests that fail today: real `{sha[:8]}-p{page}-{n}` ids and a non-numeric label gold.

**13-09: Lock and score a real hold-out (EVAL-01, EVAL-02)** — only after 13-08, and only if the engineer names samples. Repeat D-01; do not designate KM122 as hold-out.

**13-10: EVAL-03 on a closed official set** — CARRY-04 / closed `reference.json` + current `culvert_release`. Line-level `verify_reference`, not totals.

**13-11: Live AGY E2E (AGY-02)** — reload cache, throwaway elicit, vector case with screenshots + parity, independent scan case. Fix host-log envelope scan only after D-15.

---

## Verification Metadata

**Verification approach:** Goal-backward from ROADMAP success criteria, merged with PLAN must_haves (mechanism truths kept distinct from requirement-complete SCs)
**Must-haves source:** ROADMAP.md Phase 13 success criteria + PLAN 13-01..13-07 frontmatter
**Automated checks:** 12 passed, 9 failed (including two instrument reproductions)
**Human checks remaining:** AGY host session (blocked by gaps)
**Decision coverage:** 16/16 honored (non-blocking)
**Prohibitions:** judgment-tier; LLM-judge non-authoritative. Observed held: no KM122-as-hold-out, no gold prefill, no screenshot reconstruction, no unit-test-as-AGY-02, no nested MCP, guard not relaxed, waiting label not treated as EVAL-01 pass in the evidence files. Human review recommended; not a silent pass.

---
_Verified: 2026-09-20T02:51:11Z_
_Verifier: Claude (gsd-verifier)_
