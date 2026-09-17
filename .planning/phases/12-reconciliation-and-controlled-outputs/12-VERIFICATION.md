---
phase: 12-reconciliation-and-controlled-outputs
verified: 2026-09-17T15:37:16Z
status: gaps_found
score: 4/5 must-haves verified
covered_files:
  - .planning/REQUIREMENTS.md
  - .planning/ROADMAP.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-01-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-01-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-02-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-02-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-03-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-03-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-04-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-04-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-05-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-05-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-06-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-06-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-07-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-07-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-CONTEXT.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-PATTERNS.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-RESEARCH.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-REVIEW.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-VALIDATION.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/COVERAGE.md
  - src/kcs_cli/main.py
  - src/kcs_core/audit.py
  - src/kcs_core/culvert_output.py
  - src/kcs_core/culvert_reconcile.py
  - src/kcs_core/ops.py
  - src/kcs_core/profile.py
  - src/kcs_core/takeoff.py
  - src/kcs_mcp/server.py
  - tests/test_audit.py
  - tests/test_culvert_output.py
  - tests/test_culvert_reconcile.py
  - tests/test_culvert_takeoff.py
  - tests/test_kcs_mcp.py
covered_digest: "v1:sha256:9e65de3bb0a05370936f81b0220c85002a3b99878a33b50a6d4d84634403f88a"
behavior_unverified: 0
overrides_applied: 0
requirement_ids:
  - REC-01
  - REC-02
  - REC-03
  - DOC-04
  - DOC-05
  - DOC-06
  - DOC-07
  - AUD-03
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 4/5
  gaps_closed:
    - "OFFICIAL unreachable through op_culvert_output_build/release because _culvert_blockers included 'no culvert_release' (prior CR-01 deadlock)"
    - "op_culvert_output_release wrote a hashless culvert_release row; token_valid KeyError on summary_hash (prior CR-02)"
  gaps_remaining:
    - "SC5 / DOC-07: draft_blockers and official_blockers ignore purchase.json pending and file-level status, so a stale no-rule sentinel still builds a non-DRAFT set and promotes OFFICIAL"
  regressions:
    - "12-07 made the pending-blind purchase check reachable on the driver path that used to be deadlocked"
gaps:
  - truth: "Engineer sees DRAFT with watermark and unresolved list inside the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0, unresolved rows are not dropped, and CLI/MCP has no path that bypasses this gate; the culvert audit pack traces every number without demanding K95/K98 fixtures"
    status: failed
    reason: "12-07 closed the deadlock and hashless-token gaps. draft_blockers and official_blockers still walk purchase.json['rows'] only and ignore purchase['pending'] and file-level status. compute_purchase writes the no-approved-rule sentinel into pending only (rows: []). Driver-path probe: purchase-compute with no ok demand and no rule → settle rows + approve purchase rule + close reference without recompute → op_culvert_output_build status=ok draft=False with purchase.xlsx (no DRAFT stem/oddHeader) while Chưa giải still lists the sentinel → official_blockers(require_token=False)=[] → op_culvert_output_release status=ok and accepted export.json draft=false. test_doc07_release_pending_purchase_group only appends a pending row into rows; test_doc07_driver_path_release uses _purchase_ok (pending: []). Unsettled purchase is now OFFICIAL-reachable."
    artifacts:
      - path: src/kcs_core/culvert_output.py
        issue: "draft_blockers (1115-1124) and official_blockers (1229-1238) iterate purchase.get('rows') only. build_purchase_workbook still drafts on bool(pending) by default (719-722) but the op overrides draft from draft_blockers (ops.py:3600-3616)."
      - path: src/kcs_core/culvert_reconcile.py
        issue: "compute_purchase (865-897) puts the no-rule sentinel in pending only; rows stays [] when there is no ok demand."
      - path: src/kcs_core/ops.py
        issue: "op_culvert_output_build passes explicit draft= from draft_blockers, overriding the writer's pending-based default."
      - path: tests/test_culvert_output.py
        issue: "_driver_run / _purchase_ok plant pending:[]; test_doc07_release_pending_purchase_group only covers a pending row inside rows."
    missing:
      - "draft_blockers and official_blockers must treat purchase['pending'] and file-level status != 'ok' as unsettled (the same pending set the writer already uses for Chưa giải)."
      - "Driver-path test: compute_purchase sentinel (rows:[], pending:[sentinel], status:pending), approve purchase rule, do not recompute, close reference, assert op_culvert_output_build is paused/draft True and op_culvert_output_release does not promote."
      - "Do not weaken promote_set's token requirement or reintroduce _culvert_blockers as the workbook DRAFT flag."
advisory: []
unverified_prohibitions:
  - statement: "MUST NOT treat a close numeric value as a pairing key, or a _Chuan-style filename as pairing authority"
    verification: judgment
    flagged: true
    reason: "test_rec01_pair_proposal keeps unlike identities as two rows; test_rec03_not_filename_authority refuses _Chuan as expected. Judgment-tier."
  - statement: "MUST NOT coerce a missing BVTC or takeoff side into a computed zero"
    verification: judgment
    flagged: true
    reason: "test_rec01_missing_side_is_none; _cell(None) stays None. Judgment-tier."
  - statement: "MUST NOT import the earthwork remaining-row type, AEA, or the earthwork report-cell profile into culvert_reconcile.py or culvert_output.py"
    verification: judgment
    flagged: true
    reason: "No GoldenProfile / ReconcileRow / compute_aea / assert_official_writable imports in those modules. Judgment-tier."
  - statement: "MUST NOT demand K95/K98 fixtures of a culvert-only run, and MUST NOT delete the earthwork golden blocker"
    verification: judgment
    flagged: true
    reason: "test_aud03_culvert_domain_skips_golden; tests/golden/ git diff empty. Judgment-tier."
  - statement: "MUST NOT implement DRAFT as a filename stem only"
    verification: judgment
    flagged: true
    reason: "test_doc07_draft_markers (oddHeader + Chưa giải + đề xuất/đã duyệt). The pending-sentinel hole ships a non-DRAFT workbook that still has Chưa giải content — that is the FAILED truth, not this prohibition. Judgment-tier."
  - statement: "MUST NOT overwrite a source or an existing output path; MUST NOT save a .xlsm"
    verification: judgment
    flagged: true
    reason: "test_doc06_no_xlsm_save; suffix and existing-path refusals in culvert_output. Judgment-tier."
  - statement: "MUST NOT add a skip-gate parser option on CLI or MCP"
    verification: judgment
    flagged: true
    reason: "test_doc07_no_bypass; confirm=False pauses, it does not skip. Judgment-tier."
  - statement: "MUST NOT treat a closed reference token as a release license"
    verification: judgment
    flagged: true
    reason: "test_doc07_two_step; reference_blockers and release_token_current are different gates. Judgment-tier."
  - statement: "MUST NOT select staging by newest-file mtime"
    verification: judgment
    flagged: true
    reason: "culvert_output has no st_mtime; selection is by export_id. Judgment-tier."
  - statement: "MUST NOT default missing waste to 0 percent, missing stock to a length, or missing round to ROUND_UP"
    verification: judgment
    flagged: true
    reason: "test_doc05_purchase_survey_never_invents_a_default; missing fields stay pending. Judgment-tier."
  - statement: "MUST NOT use the audit-pack accepted list as the workbook DRAFT predicate"
    verification: judgment
    flagged: true
    reason: "op_culvert_output_build uses draft_blockers, not _culvert_blockers. Judgment-tier."
  - statement: "MUST NOT require the culvert_release token in the release op pre-check before write_approvals"
    verification: judgment
    flagged: true
    reason: "official_blockers(..., require_token=False) on the pre-check only. Judgment-tier."
  - statement: "MUST NOT drop the token requirement from promote_set"
    verification: judgment
    flagged: true
    reason: "promote_set still calls official_blockers(run_dir, export_id) with the default. Judgment-tier."
  - statement: "MUST NOT change official_provenance to emit the hash field; sibling gates set it explicitly"
    verification: judgment
    flagged: true
    reason: "ops.py sets summary_hash(release_payload) beside official_provenance. Judgment-tier."
  - statement: "MUST NOT edit src/kcs_core/audit.py, CLI, MCP, workbook layout, PDF export, or tests/golden/"
    verification: judgment
    flagged: true
    reason: "git log --since prior verified timestamp on audit.py / kcs_cli / kcs_mcp empty; tests/golden/ diff empty. Judgment-tier."
---

# Phase 12: Reconciliation and Controlled Outputs Verification Report

**Phase Goal:** Kỹ sư nhận bảng đối chiếu trung thực giữa BVTC và bóc tách theo từng dòng, xuất bảng khối lượng, đối chiếu và vật tư/đặt hàng ra Excel/PDF có nguồn, công thức và quyết định duyệt, với cổng DRAFT/OFFICIAL chặn bản chính thức khi còn vấn đề chưa giải, và audit pack cho phép truy từng số về nguồn.

**Verified:** 2026-09-17T15:37:16Z
**Status:** gaps_found
**Re-verification:** Yes — after 12-07 gap closure

## Goal Achievement

12-07 closed the two prior blockers: OFFICIAL is reachable through `op_culvert_output_build` then `op_culvert_output_release` with no planted ledger row, and the op-written `culvert_release` row `token_valid`s. Named tests `test_doc07_driver_path_release`, `test_doc07_token_valid_missing_hash`, and `test_doc07_release_two_step_token` all passed this pass. CLI/MCP still have no skip/force option. `promote_set` still demands a current token (default `require_token=True`).

That is not the phase goal. 12-07 made OFFICIAL reachable by switching the workbook DRAFT flag to `draft_blockers`, which inspects `purchase.json["rows"]` only. `compute_purchase` writes the no-approved-rule sentinel into `pending` only. A realistic driver sequence now builds a non-DRAFT purchase workbook whose Chưa giải sheet still lists that sentinel, then promotes OFFICIAL. 12-REVIEW CR-01 is confirmed against the source and a live driver-path probe. A 518-green suite is not evidence: the suite never takes `compute_purchase` (empty rows + pending sentinel) → rule approve without recompute → `op_culvert_output_build` → `op_culvert_output_release`.

### Independent check of 12-07 closures and 12-REVIEW CR-01

**Prior CR-01 (deadlock) — CLOSED.** `op_culvert_output_build` uses `draft_blockers` (`ops.py:3600-3603`). `op_culvert_output_release` pre-checks `official_blockers(..., require_token=False)` (`ops.py:3745-3747`). `promote_set` still calls `official_blockers(run_dir, export_id)` with the default (`culvert_output.py:1290`). `test_doc07_driver_path_release` passed.

**Prior CR-02 (hashless token) — CLOSED.** Release write sets `"summary_hash": summary_hash(payload)` (`ops.py:3778-3786`). `token_valid` dict path uses `token.get("summary_hash")` (`profile.py:156-158`). `test_doc07_token_valid_missing_hash` passed.

**12-REVIEW CR-01 (pending-blind predicates) — CONFIRMED, reachable, blocks SC5.** Live probe, no planted `culvert_release` row:

1. `compute_purchase` with only pending reconcile rows and no purchase rule → `status=pending`, `n_rows=0`, `n_pending=1`, sentinel unresolved names "no token_valid purchase rule table".
2. Settle rows.json to one ok row; write closed `culvert_reference` + approved purchase/conversion/rounding tokens; **do not recompute** purchase.
3. `draft_blockers(run_dir) == []`.
4. `op_culvert_output_build` → `status=ok`, `draft=False`, artifacts `quantity.xlsx` / `purchase.xlsx` (no DRAFT in the stem).
5. Purchase workbook: every `oddHeader` empty, A1 is the column header not a DRAFT banner, Chưa giải still lists `status=pending` plus the no-rule sentinel.
6. `official_blockers(..., require_token=False) == []`. Default `official_blockers` names only the missing step-2 token (the reason the release op is about to write).
7. `op_culvert_output_release` → `status=ok`. Accepted `export.json` exists with `draft: false` and the six-file set.

That sequence is the engineer path: compute purchase too early, approve the rule the sentinel asked for, forget to recompute, close, build, release. It is not a hand-edited fixture. `build_purchase_workbook`'s own `draft = bool(pending)` default would have kept this DRAFT; the op overrides it.

Do not defer to Phase 13. EVAL-03 consumes OFFICIAL; it does not fix this gate.

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Engineer reconciles BVTC against takeoff by component/material/unit/scope and sees both sides, the difference, and each row's status — not just a final total, and no auto-picking the closest number (REC-01, D-01) | VERIFIED | Regression: `test_rec01_two_sides_difference_status`, `test_rec01_pair_proposal`, `test_rec01_missing_side_is_none` passed. Identity-keyed `propose_rows`; missing side stays JSON null. |
| 2 | Engineer records a decision and justification for each conflict; adjustment is separated from measured geometry; unresolved stay visible; no fudge-to-match (REC-02, D-03, D-04) | VERIFIED | Regression: `test_rec02_adjustment_isolated`, `test_rec02_exclusion_unmatched` passed. `apply_adjustment` rewrites only `rows.json`. |
| 3 | Engineer closes the versioned culvert reference set after approving source/scope/rules/decisions, with expected traceable to row/cell/page; golden tests use that set; `_Chuan.xlsx`, purchase numbers, or unresolved conflicts are never authority (REC-03, D-13, D-15 step 1) | VERIFIED | Regression: `test_rec03_not_filename_authority`, `test_rec03_reference_preparing` passed. `close_reference` stays `preparing` until blockers empty. |
| 4 | Engineer exports a NEW XLSX quantity+reconcile workbook and a separate purchase workbook, then PDF via Excel COM preserving print areas; sources and accepted outputs are not overwritten; purchase numbers do not replace design/takeoff (DOC-04, DOC-05, DOC-06, D-09..D-12) | VERIFIED | Regression: `test_doc04_quantity_workbook`, `test_doc04_purchase_workbook`, `test_doc06_no_xlsm_save`, `test_doc05_purchase_survey_never_invents_a_default` passed. Quantity copies `rows.json`; purchase copies `purchase.json`. |
| 5 | Engineer sees DRAFT watermark and unresolved list INSIDE the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0; unresolved rows are not dropped; CLI/MCP has no path that bypasses this gate; culvert audit pack traces every number without demanding K95/K98 fixtures but keeps shared safety checks (DOC-07, AUD-03, D-14, D-15, D-16) | FAILED | DRAFT-in-document, missing-as-null, no skip flags, reachable OFFICIAL on the *settled* path, and the culvert audit pack **are** present (see supporting rows). Unsettled purchase (`pending` sentinel, `status: pending`, empty `rows`) still builds non-DRAFT and promotes OFFICIAL. Independently reproduced; see probe table. |

**Score:** 4/5 truths verified (0 present, behavior-unverified)

Supporting plan-level checks (not extra score rows; they do not salvage SC5):

| Item | Status | Evidence |
| --- | --- | --- |
| DRAFT markers inside workbook (oddHeader, banner, Chưa giải, đề xuất/đã duyệt), not filename-only | present when `draft=True` | `test_doc07_draft_markers` passed. Not applied on the pending-sentinel path because `draft_blockers` is empty. |
| Missing side is JSON null / Excel None, never 0 | present | `test_rec01_missing_side_is_none` passed. |
| No skip/force on culvert CLI or MCP | present | `test_doc07_no_bypass` passed. Dossier `--draft` is a different subparser and forces DRAFT, not OFFICIAL. |
| Whole-set `promote_set` all-or-nothing, by export_id, never mtime | present | `test_doc07_promote_whole_set` / `test_doc07_promote_by_export_id` / `test_doc07_promote_all_or_nothing` still in the suite; 12-07 did not drop the token requirement. |
| Reachable OFFICIAL on settled quantities/reference/purchase through the shared op, no planted token | present | `test_doc07_driver_path_release` passed. Fixture uses `_purchase_ok` (`pending: []`). |
| Fail-closed missing hash field | present | `test_doc07_token_valid_missing_hash` passed. |
| Two-step: `culvert_reference` does not license release; op writes its own hashed token | present | `test_doc07_two_step`, `test_doc07_release_two_step_token` passed. |
| Unresolved *quantity* rows still build DRAFT | present | `test_doc07_official_gate` on `_rows_run` (pending headwall) passed. |
| Pending purchase *row inside `rows`* still blocks release | present | `test_doc07_release_pending_purchase_group` appends `p2` into `rows`. Does not cover `pending`-only. |
| Culvert audit pack traces + domain discriminator; earthwork golden retained | present | `test_aud03_culvert_domain_skips_golden`, `test_aud03_culvert_accepted` passed. `tests/golden/` git diff empty. |
| CLI/MCP wrap the same ops | present | `kcs_cli/main.py`, `kcs_mcp/server.py` `culvert_output_build` / `culvert_output_release`. That is why both drivers share the pending-blind hole. |

### Code Review Findings (12-REVIEW.md)

Independently verified against source + a live probe. Not trusted from the review text.

| ID | Review claim | Verifier result |
| --- | --- | --- |
| Prior CR-01 (deadlock) | CLI/MCP cannot promote OFFICIAL | CLOSED. Driver-path test green. |
| Prior CR-02 (hashless token) | Release op writes no `summary_hash`; `token_valid` KeyErrors | CLOSED. Named test green; source sets the hash. |
| Prior WR-01 | Green tests never took the driver path | CLOSED for the *settled* path. Still true for the pending-sentinel path. |
| 12-REVIEW CR-01 | `draft_blockers` / `official_blockers` ignore `pending` and file `status` | CONFIRMED. Blocker. Probe released OFFICIAL. |
| WR-01 (PDF not all-or-nothing) | prior WR-02 | CONFIRMED in source (`export_workbooks_pdf` writes each PDF immediately). Warning, not the SC5 miss. |
| WR-02 (`content_check` oddHeader-only) | prior WR-05 | CONFIRMED (`culvert_output.py:869-871`). Warning. The probe did not need this: the workbook had *no* DRAFT marker at all. |
| WR-03 (`op_pending` ok while D-15 blocks) | prior WR-06 | CONFIRMED (`ops.py:1400-1446` lists reconcile groups only). Warning. |
| WR-04 (unclean BVTC → `InvalidOperation`) | prior WR-04 | CONFIRMED in source. Warning for REC-02 robustness. |
| IN-01 | build-op docstring still describes the deadlock predicate | CONFIRMED (`ops.py:3592-3594`). Info. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/kcs_core/culvert_reconcile.py` | ReconcileError, propose_rows, apply_adjustment, approve_group, compute_purchase, close_reference, verify_reference | VERIFIED | Substantive. `compute_purchase` sentinel-in-pending is the data shape the gate misses. |
| `src/kcs_core/culvert_output.py` | OutputError, builders, draft_blockers, official_blockers, promote_set | VERIFIED (files) / HOLLOW on purchase-pending DRAFT | `draft_blockers` / `official_blockers` exist and are wired; they do not see `pending`. |
| `src/kcs_core/ops.py` | op_culvert_reconcile_*, purchase_compute, reference_*, output_build/export/release | VERIFIED (exists, wired) | Build op takes draft from `draft_blockers` and overrides the writer's pending default. Release pre-check `require_token=False` then hashed write then `promote_set`. |
| `src/kcs_core/profile.py` | `token_valid` dict path fail-closed | VERIFIED | `token.get("summary_hash")`. |
| `src/kcs_core/audit.py` | `_run_domain`, `_culvert_blockers`, culvert keys | VERIFIED | Untouched by 12-07 (`git log --since` empty). Accepted-list is no longer the workbook DRAFT flag. |
| `src/kcs_core/takeoff.py` | `RULE_KINDS` includes `purchase` | VERIFIED | Unchanged this round. |
| `src/kcs_cli/main.py` | `--output-build` / `--output-release` | VERIFIED | Same ops. No skip flag. |
| `src/kcs_mcp/server.py` | typed tools wrapping one op each | VERIFIED | `culvert_output_release` does not expose `confirm`; default True. |
| `tests/test_culvert_output.py` | driver-path OFFICIAL + fail-closed hash | VERIFIED as files; hole untested | `test_doc07_driver_path_release` plants `_purchase_ok`. |

`gsd_run query verify.artifacts` on 12-07-PLAN: 4/4 passed (existence/pattern only — does not prove the pending predicate).

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `culvert_reconcile.py` | `takeoff.py` | copies `qty_native`; never calls `compute` | WIRED | Unchanged. |
| `kcs_mcp/server.py` | `ops.py` | each tool wraps one op | WIRED | Same hole as CLI. |
| `kcs_cli/main.py` | `ops.py` | `--output-build` / `--output-release` | WIRED | |
| `culvert_output.py` | `office.py` | `export_pdf` only | WIRED | No `ExportAsFixedFormat`. |
| `ops.py` | `culvert_output.py` | build draft flag from `draft_blockers` | WIRED | Pattern found. Predicate incomplete (see truth 5). |
| `ops.py` | `culvert_output.py` | release pre-check `require_token=False`, then hashed write, then `promote_set` | WIRED | Prior NOT_WIRED deadlock is closed. |
| `ops.py` | `profile.py` | `summary_hash` on the culvert_release row; `token_valid` uses `.get` | WIRED | Prior hashless-token gap is closed. |
| `audit.py` | `golden_gate.py` | culvert path never calls `assert_official_writable` | WIRED | `tests/golden/` untouched. |

`gsd_run query verify.key-links` on 12-07-PLAN: 3/3 pattern-verified. Pattern presence is not the pending-set check.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| quantity workbook Đối chiếu | BVTC / takeoff / difference | `run/culvert/reconcile/rows.json` (copied) | yes | FLOWING |
| quantity workbook | missing side | `_cell(None)` → openpyxl None | null, not 0 | FLOWING |
| purchase workbook Vật tư | purchase_qty / waste / stock | `purchase.json["rows"]` | yes when rows exist | FLOWING |
| purchase workbook Chưa giải | pending sentinel | `purchase.json["pending"]` | yes — written even when draft=False | FLOWING (into the sheet) / DISCONNECTED from the DRAFT/OFFICIAL predicate |
| DRAFT marker | oddHeader + banner | written only when op `draft=True` | skipped on pending-sentinel path | HOLLOW for unsettled purchase |
| OFFICIAL accepted set | six files under `run/culvert/output/<export_id>/` | `promote_set` after op-written token | yes on settled path **and** on pending-sentinel path | FLOWING — including the case that must not |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| 12-07 driver-path OFFICIAL (settled purchase) | `pytest tests/test_culvert_output.py::test_doc07_driver_path_release ::test_doc07_token_valid_missing_hash ::test_doc07_official_gate ::test_doc07_release_two_step_token ::test_doc07_no_bypass ::test_doc07_two_step` | 6 passed | PASS (settled path) |
| REC-01/02/03 + DOC-04/06 + AUD-03 regression | `pytest … -k "test_rec01_* or test_rec02_adjustment_isolated or … or test_aud03_culvert_accepted"` | 16 passed | PASS |
| Pending-sentinel driver path (no planted token) | `compute_purchase` (pending-only rows, no rule) → settle + approve rule + close, no recompute → `op_culvert_output_build` → synthetic PDFs → `op_culvert_output_release` | build `ok`/`draft=False`; Chưa giải lists sentinel; release `ok`; accepted `draft: false` | FAIL |
| `tests/golden/` regression | `git diff --stat -- tests/golden/` | empty | PASS |

### Probe Execution

| Probe | Command | Result | Status |
| --- | --- | --- | --- |
| — | no `scripts/*/tests/probe-*.sh` declared for this phase | skipped | SKIP |

No phase-declared probe scripts. The pending-sentinel Python probe above is the Step 7b evidence for SC5.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| REC-01 | 12-01, 12-02 | Two-sided identity reconcile | SATISFIED | named rec01 tests, regression this pass |
| REC-02 | 12-02 | Isolated adjustment + group approve + unresolved visible | SATISFIED | named rec02 tests. WR-04 unclean-crash remains a robustness warning. |
| REC-03 | 12-04 | Versioned reference set | SATISFIED | named rec03 tests; close does not write `culvert_release` |
| DOC-04 | 12-05 | Quantity+reconcile XLSX | SATISFIED | test_doc04_quantity_workbook |
| DOC-05 | 12-03, 12-05 | Purchase table from approved basis | SATISFIED | RULE_KINDS + compute_purchase + purchase workbook. Survey never invents defaults. The OFFICIAL hole is DOC-07, not a missing purchase writer. |
| DOC-06 | 12-01, 12-05 | PDF via Excel COM, print areas, content check | SATISFIED | host probe + export path unchanged by 12-07 |
| DOC-07 | 12-01, 12-05, 12-06, 12-07 | DRAFT in-document; OFFICIAL gate; no bypass | BLOCKED | Deadlock closed. No skip flags. Unsettled purchase (`pending` only) still ships non-DRAFT and promotes OFFICIAL. REQUIREMENTS.md already ticks DOC-07 Complete — that checkbox is not evidence. |
| AUD-03 | 12-01, 12-06 | Culvert audit pack, no K95/K98 demand, shared safety kept | SATISFIED | domain discriminator + quantities.culvert + outputs.culvert_export + earthwork golden retained. Pack structure is not the pending-gate miss. |

No orphaned Phase 12 requirement IDs. Plans claim REC-01, REC-02, REC-03, DOC-04, DOC-05, DOC-06, DOC-07, AUD-03.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| tests/test_culvert_reconcile.py | REC-01, REC-02, REC-03 | yes | 0 | no | value / behavioral | OK for rec01-03 |
| tests/test_culvert_output.py | DOC-04..07 | yes | 0 (excel skip is host-probe helper only) | no | value / behavioral | `test_doc07_driver_path_release` uses `_purchase_ok`. `test_doc07_release_pending_purchase_group` only mutates `rows`. Pending-only sentinel untested. |
| tests/test_audit.py | AUD-03 | yes | 0 | no | value | OK |
| tests/test_kcs_mcp.py | CLI/MCP parity | yes | 0 | no | membership | tools wrap the same ops |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 1 (`test_doc07_release_pending_purchase_group` does not prove D-08 for `pending`-only) → already the FAILED truth, not merely a weak test.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| src/kcs_core/culvert_output.py | 1115-1124, 1229-1238 | DRAFT/OFFICIAL purchase check walks `rows` only | Blocker | Empty `rows` + nonempty `pending` + `status: pending` builds non-DRAFT and promotes OFFICIAL. File modified since prior `verified:` (2f89e3e). Probe red. |
| src/kcs_core/ops.py | 3600-3616 | explicit `draft=` overrides writer's `bool(pending)` default | Blocker | Same hole; the writer would have drafted. |
| src/kcs_core/culvert_output.py | 784-810 | PDF written immediately; existing path refused | Warning | Failed content check bricks `--output-export` (WR-01 / prior WR-02) |
| src/kcs_core/culvert_output.py | 869-871 | DRAFT detected from oddHeader only | Warning | Banner-only workbook classified non-draft (WR-02 / prior WR-05) |
| src/kcs_core/ops.py | 1400-1446 | `op_pending` ignores reference/release | Warning | "nothing pending" while D-15 still blocks (WR-03 / prior WR-06) |
| src/kcs_core/ops.py | 3359-3362 | no `DecimalException` on propose | Warning | Unclean BVTC crashes propose (WR-04) |
| src/kcs_core/ops.py | 3592-3594 | docstring still says "any culvert accepted condition" | Info | IN-01; can "restore" the deadlock predicate from the comment |
| tests/test_culvert_output.py | 210-244, 343-388, 1040-1065 | Fixture covers `rows` pending, not `pending`-only | Warning | Suite green on the hole |

No `TBD` / `FIXME` / `XXX` in the phase-modified core files.

### Advisory (New Scope, Unevidenced)

None. The pending-blind gate is in-contract (file modified since 2026-09-17T12:16:42Z) and has a reproducible probe — it stays a blocker, not advisory. Prior WR-02..WR-06 remain warnings, not newly promoted.

### Decision Coverage

All 16 CONTEXT.md decisions (D-01..D-16) are substring-honored in shipped artifacts (`gsd_run query check.decision-coverage-verify` → honored 16/16, blocking false). That gate does not prove D-08's *runtime* "one pending group never licenses the table" for a sentinel that lives only in `pending`. That miss is the FAILED truth above, not a decision-coverage warning.

### Human Verification Required

None that change status. The OFFICIAL miss is programmatic. DRAFT-in-PDF text on the *intended* draft path was already observed by named Excel tests on this host in the prior pass; 12-07 did not retouch PDF export.

### Gaps Summary

12-07 delivered reachable OFFICIAL on the settled driver path and a fail-closed hash field. It did not deliver "OFFICIAL only when purchase is settled."

Root cause is one incomplete predicate used in two places:

1. `compute_purchase` puts the no-rule sentinel in `pending` only. When there is no ok demand, `rows` is `[]` and `status` is `pending`.
2. `draft_blockers` and `official_blockers` iterate `purchase["rows"]` only. Empty rows are vacuously ok. File-level `status` is ignored.
3. `op_culvert_output_build` passes that empty-blocker `draft=False` into `build_purchase_workbook`, overriding the writer's `draft = bool(pending)` default. Chưa giải still lists the sentinel; the workbook has no watermark.
4. Release pre-check with `require_token=False` sees no purchase reason, writes the hashed token, and `promote_set` accepts the set.

Tests hide this by planting `_purchase_ok` (`pending: []`) and by appending a pending *row* into `rows` (`test_doc07_release_pending_purchase_group`).

Fix both predicates to use the same pending set the writer already uses (rows + pending, plus file-level status), pin it with a driver-path test that must go red until the gate holds, then re-verify. Do not reintroduce `_culvert_blockers` as the workbook DRAFT flag. Do not treat Phase 13 EVAL-03 as the closure path.

---

_Verified: 2026-09-17T15:37:16Z_
_Verifier: Claude (gsd-verifier)_
