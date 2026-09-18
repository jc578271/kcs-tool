---
phase: 12-reconciliation-and-controlled-outputs
verified: 2026-09-18T12:18:06Z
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
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-08-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-08-SUMMARY.md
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
covered_digest: "v1:sha256:4620063afd425a4b997d82aa9c4d28fd82882eecd16d9b2c470213db96934a1a"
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
    - "SC5 / DOC-07 pending-blind: draft_blockers and official_blockers ignored purchase.json pending and file-level status, so a no-rule sentinel that lived only in pending could build a non-DRAFT set and promote OFFICIAL"
  gaps_remaining:
    - "SC5 / DOC-07 CR-02: _purchase_unsettled settles from the purchase artefact alone; a table computed under a purchase rule that has since been re-approved with different decision fields still builds non-DRAFT and promotes OFFICIAL"
  regressions: []
gaps:
  - truth: "Engineer sees DRAFT with watermark and unresolved list inside the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0, unresolved rows are not dropped, and CLI/MCP has no path that bypasses this gate; the culvert audit pack traces every number without demanding K95/K98 fixtures"
    status: failed
    reason: "12-08 closed the pending-only sentinel. The same 'settle without recompute' class remains for a superseded purchase rule. Independent op-path probe: approve p1 (waste 10, stock 6) via op_culvert_rule_propose/approve, op_culvert_purchase_compute writes purchase_qty 2 / status ok / pending [], re-propose+re-approve p1 (waste 0, stock 12) without recomputing, close reference, op_culvert_output_build status=ok draft=False, official_blockers(require_token=False)=[], op_culvert_output_release status=ok, six-file accepted set with audit.json kind=accepted. Released workbook prints So mua (de xuat)=2 / Hao hut (%)=10; recomputing against the current rule yields 1. DOC-07 requires current decisions; D-08's own official_blockers sentence ('an order quantity that no approved rule grounds is never released') only checks that some current culvert_rule/purchase token exists, not that the persisted numbers match it."
    artifacts:
      - path: src/kcs_core/culvert_output.py
        issue: "_purchase_unsettled(purchase) (1097-1126) decides settled from file status plus non-ok rows/pending only. official_blockers fetches approved_rule(run_dir, 'purchase') at 1240 and discards the table after an is-None check. No comparison of persisted waste_pct/stock_length/basis/round_* against the rule that is approved now."
      - path: src/kcs_core/culvert_reconcile.py
        issue: "compute_purchase (785-905) derives order numbers from the current token_valid purchase table and persists status/rows/pending/note with no summary_hash or version of that table. Re-approving a corrected table does not stale-date purchase.json."
      - path: src/kcs_core/takeoff.py
        issue: "approve_rule (1738-1775) hashes rules/purchase.json only; docstring states the table is NOT rewritten. op_culvert_rule_approve (ops.py:2688-2717) appends a fresh token and never invalidates reconcile/purchase.json."
      - path: tests/test_culvert_output.py
        issue: "test_doc07_driver_path_pending_purchase_sentinel covers no-rule pending-only. test_doc07_driver_path_release plants _purchase_ok. No body re-approves a changed purchase rule after compute and asserts the set stays DRAFT."
    missing:
      - "Cross-check persisted ok purchase rows against the currently-approved purchase rule table (PURCHASE_DECISION_FIELDS) inside the shared _purchase_unsettled helper, and pass that table from both draft_blockers (approved_rule, never takeoff.rule_path) and official_blockers (keep the existing is-None reason, then pass the payload)."
      - "Driver-path test: compute_purchase under a full p1, re-propose+re-approve the same rule_id with one decision field changed, do not recompute, close reference, assert op_culvert_output_build is paused/draft True and op_culvert_output_release does not promote."
      - "Keep the 12-08 pending/status reasons. Do not drop promote_set's default token requirement. Do not retarget the workbook DRAFT flag onto the audit accepted list."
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
    reason: "test_doc07_draft_markers (oddHeader + Chua giai + de xuat/da duyet). The CR-02 hole ships a non-DRAFT workbook whose numbers are ungrounded by the current rule — that is the FAILED truth, not this prohibition. Judgment-tier."
  - statement: "MUST NOT overwrite a source or an existing output path; MUST NOT save a .xlsm"
    verification: judgment
    flagged: true
    reason: "test_doc06_no_xlsm_save; suffix and existing-path refusals in culvert_output. Judgment-tier."
  - statement: "MUST NOT add a skip-gate parser option on CLI or MCP"
    verification: judgment
    flagged: true
    reason: "test_doc07_no_bypass; confirm=False pauses, it does not skip. Dossier --draft is a different subparser and forces DRAFT. Judgment-tier."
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
    reason: "promote_set still calls official_blockers(run_dir, export_id) with the default (culvert_output.py:1306). Judgment-tier."
  - statement: "MUST NOT change official_provenance to emit the hash field; sibling gates set it explicitly"
    verification: judgment
    flagged: true
    reason: "ops.py sets summary_hash(release_payload) beside official_provenance. Judgment-tier."
  - statement: "MUST NOT edit src/kcs_core/audit.py, CLI, MCP, workbook layout, PDF export, or tests/golden/"
    verification: judgment
    flagged: true
    reason: "12-08 git log on audit.py / kcs_cli / kcs_mcp empty; tests/golden/ diff empty. Judgment-tier."
  - statement: "MUST NOT ignore purchase pending or file-level status when deciding DRAFT vs OFFICIAL"
    verification: judgment
    flagged: true
    reason: "12-08 implemented this; test_doc07_driver_path_pending_purchase_sentinel passed and a forced-draft=false probe still names pending in official_blockers. Judgment-tier, now evidenced — still flagged, not a silent pass."
---

# Phase 12: Reconciliation and Controlled Outputs Verification Report

**Phase Goal:** Kỹ sư nhận bảng đối chiếu trung thực giữa BVTC và bóc tách theo từng dòng, xuất bảng khối lượng, đối chiếu và vật tư/đặt hàng ra Excel/PDF có nguồn, công thức và quyết định duyệt, với cổng DRAFT/OFFICIAL chặn bản chính thức khi còn vấn đề chưa giải, và audit pack cho phép truy từng số về nguồn.

**Verified:** 2026-09-18T12:18:06Z
**Status:** gaps_found
**Re-verification:** Yes — after 12-08 gap closure. Previous report (2026-09-17T15:37:16Z) is rewritten here.

## Goal Achievement

12-08 closed the carried-forward pending-blind hole. `_purchase_unsettled` is shared by `draft_blockers` and `official_blockers`. `test_doc07_driver_path_pending_purchase_sentinel` passed. An independent probe that forced the staged manifest `draft` flag to `false` still saw purchase pending reasons in `official_blockers` and `op_culvert_output_release` stayed `paused` with no accepted set. The settled 12-07 driver path (`test_doc07_driver_path_release`) still reaches OFFICIAL. `promote_set` still calls `official_blockers(run_dir, export_id)` with the default token requirement. CLI/MCP still have no skip/force option. Goldens are untouched.

That is not the phase goal. DOC-07 and SC5 require OFFICIAL only when the mandatory scope has **current** decisions. `_purchase_unsettled` still treats a `status: ok` / `pending: []` purchase table as settled even when every printed order number was computed under a purchase rule that is no longer the approved-and-current table. 12-REVIEW CR-02 is **CONFIRMED** against the source and a live driver-path probe that used the real propose/approve/compute/build/release ops. A green `tests/test_culvert_output.py` (24 passed on the prior review; the named DOC-07 bodies passed this pass) is not evidence: the suite never takes approve-rule → `--purchase-compute` → re-approve a *corrected* rule → `--output-build` → `--output-release`.

Do not defer to Phase 13. EVAL-03 consumes OFFICIAL; it does not bind purchase numbers to the rule that is approved now.

### Previously recorded gap (pending-blind) — CLOSED

The 2026-09-17 remaining gap named three missing items: treat `purchase.json` `pending` and file-level `status` as unsettled; pin it with a compute_purchase-sentinel driver-path test; do not weaken `promote_set`'s token requirement or restore `_culvert_blockers` as the workbook DRAFT flag.

| Missing item (prior report) | This tree |
| --- | --- |
| Predicates see `pending` + file-level `status` | `_purchase_unsettled` (`culvert_output.py:1097-1126`) called from `draft_blockers:1148` and `official_blockers:1254`. |
| Driver-path sentinel test | `test_doc07_driver_path_pending_purchase_sentinel` passed. Forced-`draft=false` probe: `official_blockers(..., require_token=False)` still named the pending status and the no-rule sentinel; release `paused`; accepted `export.json` absent. |
| Do not weaken token / do not retarget DRAFT onto the audit list | `promote_set:1306` still `official_blockers(run_dir, export_id)`. `ops.py:3600` still takes draft from `draft_blockers`. 12-08 did not edit `ops.py` / `audit.py` / CLI / MCP. |

### 12-REVIEW CR-02 — CONFIRMED (blocks SC5 / DOC-07)

Not trusted from the review text. Reproduced this pass through documented ops, not a planted `purchase.json`:

1. `op_culvert_rule_propose` / `op_culvert_rule_approve` `--kind purchase` with `p1: C30 waste_pct 10, stock_length 6, ROUND_UP, round_step 1`.
2. `op_culvert_purchase_compute` → `status=ok`, one row `purchase_qty: "2"`, `waste_pct: "10"`, `pending: []`.
3. Re-propose / re-approve the same `rule_id` with `waste_pct 0, stock_length 12`. `approved_rule` now returns waste 0 / stock 12. `purchase.json` still waste 10 / qty 2.
4. Closed current `culvert_reference` (same plant the 12-08 sentinel test uses after compute — `close_reference` is not the hole).
5. `draft_blockers(run_dir) == []`.
6. `op_culvert_output_build` → `status=ok`, `draft=False`, stem `purchase.xlsx` (no DRAFT).
7. Host-fake PDFs recorded with the build's own `draft` flag.
8. `official_blockers(..., require_token=False) == []`. Default `official_blockers` names only the missing step-2 token (the reason the release op is about to write).
9. `op_culvert_output_release` → `status=ok`. Accepted six-file set (`audit.json`, `export.json`, `purchase.pdf`, `purchase.xlsx`, `quantity.pdf`, `quantity.xlsx`). `audit.json` `kind: accepted`, `checkpoints: []`. `export.json` `draft: false`.
10. Released `Vật tư` row: `Hao hụt (%) = 10`, `Chiều dài thương phẩm = 6`, `Số mua (đề xuất) = 2`. Calling `compute_purchase` *now* against the current rule yields `waste_pct 0`, `stock_length 12`, `purchase_qty 1`.

That sequence is the engineer path: compute purchase, correct the rule the way `approve_rule` documents (re-propose, then re-approve; the table is not rewritten in place), forget to recompute, close, build, release. It is not a hand-edited fixture.

DOC-07: "chỉ phát hành OFFICIAL khi toàn bộ phạm vi bắt buộc có dữ liệu, **quyết định hiện hành** và kiểm tra đạt". D-08 / the `official_blockers` docstring: "an order quantity that no approved rule grounds is never released". After step 3 the printed numbers are grounded by no currently approved rule. 12-08's plan scope was the no-rule sentinel; the phase goal and DOC-07 are not that narrow.

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Engineer reconciles BVTC against takeoff by component/material/unit/scope and sees both sides, the difference, and each row's status — not just a final total, and no auto-picking the closest number (REC-01, D-01) | VERIFIED | Regression: `test_rec01_two_sides_difference_status`, `test_rec01_pair_proposal`, `test_rec01_missing_side_is_none` passed. |
| 2 | Engineer records a decision and justification for each conflict; adjustment is separated from measured geometry; unresolved stay visible; no fudge-to-match (REC-02, D-03, D-04) | VERIFIED | Regression: `test_rec02_adjustment_isolated` passed. |
| 3 | Engineer closes the versioned culvert reference set after approving source/scope/rules/decisions, with expected traceable to row/cell/page; golden tests use that set; `_Chuan.xlsx`, purchase numbers, or unresolved conflicts are never authority (REC-03, D-13, D-15 step 1) | VERIFIED | Regression: `test_rec03_not_filename_authority` passed. `close_reference` stays `preparing` until blockers empty. |
| 4 | Engineer exports a NEW XLSX quantity+reconcile workbook and a separate purchase workbook, then PDF via Excel COM preserving print areas; sources and accepted outputs are not overwritten; purchase numbers do not replace design/takeoff (DOC-04, DOC-05, DOC-06, D-09..D-12) | VERIFIED | Regression: `test_doc04_quantity_workbook`, `test_doc04_purchase_workbook`, `test_doc06_no_xlsm_save` passed. Quantity copies `rows.json`; purchase copies `purchase.json` (that copy-without-recompute is also why CR-02's stale numbers reach paper). |
| 5 | Engineer sees DRAFT watermark and unresolved list INSIDE the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0; unresolved rows are not dropped; CLI/MCP has no path that bypasses this gate; culvert audit pack traces every number without demanding K95/K98 fixtures but keeps shared safety checks (DOC-07, AUD-03, D-14, D-15, D-16) | FAILED | Pending-sentinel, DRAFT-in-document, missing-as-null, no skip flags, reachable OFFICIAL on the *settled-and-current* path, and the culvert audit pack **are** present (see supporting rows). A purchase table computed under a superseded rule still builds non-DRAFT and promotes OFFICIAL. Independently reproduced; see CR-02 above. |

**Score:** 4/5 truths verified (0 present, behavior-unverified)

Supporting plan-level checks (not extra score rows; they do not salvage SC5):

| Item | Status | Evidence |
| --- | --- | --- |
| 12-08 pending-only sentinel keeps DRAFT and blocks OFFICIAL | closed | `test_doc07_driver_path_pending_purchase_sentinel` passed. Forced-`draft=false` probe still paused release. |
| DRAFT markers inside workbook (oddHeader, banner, Chưa giải), not filename-only | present when `draft=True` | `test_doc07_draft_markers` in the suite. Not applied on the CR-02 path because `draft_blockers` is empty. |
| Missing side is JSON null / Excel None, never 0 | present | `test_rec01_missing_side_is_none` passed. |
| No skip/force on culvert CLI or MCP | present | `test_doc07_no_bypass` passed. Dossier `--draft` is a different subparser and forces DRAFT, not OFFICIAL. |
| Whole-set `promote_set` all-or-nothing, by export_id, never mtime | present | `promote_set:1306` still default `require_token=True`. |
| Reachable OFFICIAL on settled current quantities/reference/purchase through the shared op | present | `test_doc07_driver_path_release` passed. Fixture uses `_purchase_ok` and never re-approves a changed rule. |
| Fail-closed missing hash field | present | `test_doc07_token_valid_missing_hash` passed. |
| Two-step: `culvert_reference` does not license release | present | `test_doc07_two_step` passed. |
| Unresolved quantity rows still build DRAFT | present | `test_doc07_official_gate` passed. |
| Pending purchase row inside `rows` still blocks release | present | `test_doc07_release_pending_purchase_group` passed. |
| Culvert audit pack traces + domain discriminator; earthwork golden retained | present | `test_aud03_culvert_domain_skips_golden`, `test_aud03_culvert_accepted` passed. `tests/golden/` git diff empty. Pack uses `official_blockers`, so it classified the CR-02 set `accepted`. |
| CLI/MCP wrap the same ops | present | `kcs_cli/main.py`, `kcs_mcp/server.py` `culvert_output_build` / `culvert_output_release`. Both drivers share the stale-rule hole. |

### Code Review Findings (12-REVIEW.md)

Independently verified against source + live probes. Not trusted from the review text.

| ID | Review claim | Verifier result |
| --- | --- | --- |
| Prior CR-01 (deadlock) | CLI/MCP cannot promote OFFICIAL | CLOSED (12-07). Driver-path test green. |
| Prior CR-02 (hashless token) | Release op writes no `summary_hash` | CLOSED (12-07). Named test green. |
| 12-08 CR-01 (pending-blind predicates) | `draft_blockers` / `official_blockers` ignore `pending` and file `status` | CLOSED. Helper + named test + forced-`draft=false` probe. |
| **12-REVIEW CR-02 (stale purchase vs current rule)** | `_purchase_unsettled` settles from the artefact alone; re-approving a corrected rule does not block OFFICIAL | **CONFIRMED. Blocker.** Live probe released OFFICIAL with `Số mua = 2` against a current rule that yields 1. |
| WR-01 (PDF not all-or-nothing) | prior WR-02 | CONFIRMED in source (`export_workbooks_pdf` writes each PDF immediately). Warning. Unchanged by 12-08. |
| WR-02 (`content_check` oddHeader-only) | prior WR-05 | CONFIRMED (`culvert_output.py:869-871`). Warning. The CR-02 workbook had *no* DRAFT marker at all. |
| WR-03 (`op_pending` ok while D-15 blocks) | prior WR-06 | CONFIRMED (`ops.py` lists reconcile groups). Warning. Out of 12-08 file list. |
| WR-04 (unclean BVTC → `InvalidOperation`) | prior WR-04 | CONFIRMED in source. Warning. Out of 12-08 file list. |
| WR-05 (pending reasons duplicated) | new in 12-08 | CONFIRMED in source (`rows + pending` concatenation; `compute_purchase` pending is a filtered view of `rows` for demand rows). Warning — fail-closed, inflated count. Sentinel-only path does not duplicate (sentinel is inserted into `pending` only). |
| IN-01 | build-op docstring still describes the deadlock predicate | CONFIRMED (`ops.py:3592-3594`). Info. |
| IN-02 | sentinel test does not isolate `official_blockers` | CONFIRMED as a test hole. Behaviour of that half is correct: forced-`draft=false` probe this pass. |
| IN-03 | writer default remains `draft = bool(pending)` | CONFIRMED. Not reachable through the build op. Info. |
| IN-04 | dead `or` fallback in `promote_set` audit message | CONFIRMED in source (`:1333-1338`). Info. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/culvert_reconcile.py` | ReconcileError, propose_rows, apply_adjustment, approve_group, compute_purchase, close_reference, verify_reference | VERIFIED (files) | Substantive. `compute_purchase` still persists no binding to the rule table it read — that is the CR-02 data shape. |
| `src/kcs_core/culvert_output.py` | OutputError, builders, `_purchase_unsettled`, draft_blockers, official_blockers, promote_set | VERIFIED (files) / HOLLOW on current-rule binding | Pending/status half is wired. Helper does not see a superseded rule. |
| `src/kcs_core/ops.py` | op_culvert_reconcile_*, purchase_compute, rule_propose/approve, reference_*, output_build/export/release | VERIFIED (exists, wired) | Build op takes draft from `draft_blockers`. Rule approve does not invalidate `purchase.json`. |
| `src/kcs_core/profile.py` | `token_valid` dict path fail-closed | VERIFIED | Unchanged this round. |
| `src/kcs_core/audit.py` | `_run_domain`, `_culvert_blockers`, culvert keys | VERIFIED | `_culvert_blockers` delegates to `official_blockers`, so the CR-02 set is `accepted`. Untouched by 12-08. |
| `src/kcs_core/takeoff.py` | `approve_rule` hashes the stored table | VERIFIED | Does not stale-date `purchase.json`. |
| `src/kcs_cli/main.py` | `--output-build` / `--output-release` | VERIFIED | Same ops. No skip flag. |
| `src/kcs_mcp/server.py` | typed tools wrapping one op each | VERIFIED | `culvert_output_release` does not expose `confirm`; default True. |
| `tests/test_culvert_output.py` | sentinel driver path + 12-07 settled path | VERIFIED as files; stale-rule untested | `test_doc07_driver_path_pending_purchase_sentinel` present. No CR-02 body. |

`gsd_run query verify.artifacts` on 12-08-PLAN: 2/2 passed (existence/pattern only — does not prove current-rule binding).

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| `culvert_output.py` | `culvert_reconcile.py` | predicates read `purchase.json` pending and status | WIRED | 12-08 contract. Pattern found. Does not bind to the current rule table. |
| `ops.py` | `culvert_output.py` | build draft flag from `draft_blockers` | WIRED | Unchanged; 12-08 did not retouch ops.py. |
| `culvert_output.py` | `culvert_output.py` | `promote_set` → `official_blockers(run_dir, export_id)` default token | WIRED | Line 1306. Automated `verify.key-links` reported false (same-file pattern miss); the call is present with the default. |
| `culvert_reconcile.py` | `takeoff.py` | copies `qty_native`; never calls `compute` | WIRED | Unchanged. |
| `kcs_mcp/server.py` | `ops.py` | each tool wraps one op | WIRED | Same stale-rule hole as CLI. |
| `kcs_cli/main.py` | `ops.py` | `--output-build` / `--output-release` | WIRED | |
| `culvert_output.py` | `office.py` | `export_pdf` only | WIRED | |
| `ops.py` | `takeoff.py` | `op_culvert_rule_approve` → `approve_rule` → ledger only | WIRED | No edge to `purchase.json`. |
| `audit.py` | `culvert_output.py` | `_culvert_blockers` → `official_blockers` | WIRED | Pack agrees with the hole. |
| `audit.py` | `golden_gate.py` | culvert path never calls `assert_official_writable` | WIRED | `tests/golden/` untouched. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| quantity workbook Đối chiếu | BVTC / takeoff / difference | `run/culvert/reconcile/rows.json` (copied) | yes | FLOWING |
| quantity workbook | missing side | `_cell(None)` → openpyxl None | null, not 0 | FLOWING |
| purchase workbook Vật tư | purchase_qty / waste / stock | `purchase.json["rows"]` copied verbatim | yes — including numbers from a superseded rule | FLOWING (into the sheet) / DISCONNECTED from the currently-approved rule table |
| purchase workbook Chưa giải | pending sentinel | `purchase.json["pending"]` | yes; 12-08 now also feeds the DRAFT/OFFICIAL predicate | FLOWING |
| DRAFT marker | oddHeader + banner | written only when op `draft=True` | skipped on the CR-02 path | HOLLOW for a superseded purchase rule |
| OFFICIAL accepted set | six files under `run/culvert/output/<export_id>/` | `promote_set` after op-written token | yes on settled-current path **and** on stale-rule path | FLOWING — including the case that must not |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| 12-08 pending-sentinel driver path | `pytest tests/test_culvert_output.py::test_doc07_driver_path_pending_purchase_sentinel` plus 12-07 DOC-07 bodies | 7 passed | PASS (pending-blind closed) |
| REC-01/02/03 + DOC-04/06 + AUD-03 regression | named rec01/rec02/rec03/doc04/doc06/aud03 tests | 10 passed | PASS |
| Forced-`draft=false` official half of 12-08 | compute_purchase sentinel → settle without recompute → build DRAFT → flip manifest draft → `official_blockers` / release | purchase pending reasons remain; release `paused`; no accepted set | PASS (12-08 official half) |
| CR-02 stale-rule driver path | real `op_culvert_rule_propose/approve` → `op_culvert_purchase_compute` → re-approve corrected rule, no recompute → `op_culvert_output_build` → synthetic PDFs → `op_culvert_output_release` | build `ok`/`draft=False`; release `ok`; accepted `draft: false`; cells 2 / 10; current rule yields 1 | FAIL |
| `tests/golden/` regression | `git diff --stat -- tests/golden/` | empty | PASS |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | no `scripts/*/tests/probe-*.sh` declared for this phase | skipped | SKIP |

No phase-declared probe scripts. The CR-02 Python probe above is the Step 7b evidence for SC5.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| REC-01 | 12-01, 12-02 | Two-sided identity reconcile | SATISFIED | named rec01 tests, regression this pass |
| REC-02 | 12-02 | Isolated adjustment + group approve + unresolved visible | SATISFIED | named rec02 tests. WR-04 unclean-crash remains a robustness warning. |
| REC-03 | 12-04 | Versioned reference set | SATISFIED | named rec03 tests; close does not write `culvert_release` |
| DOC-04 | 12-05 | Quantity+reconcile XLSX | SATISFIED | test_doc04_quantity_workbook |
| DOC-05 | 12-03, 12-05 | Purchase table from approved basis | SATISFIED | RULE_KINDS + compute_purchase + purchase workbook. Survey never invents defaults. The OFFICIAL hole is DOC-07 (current-decision binding), not a missing purchase writer. |
| DOC-06 | 12-01, 12-05 | PDF via Excel COM, print areas, content check | SATISFIED | host probe + export path unchanged by 12-08 |
| DOC-07 | 12-01, 12-05, 12-06, 12-07, 12-08 | DRAFT in-document; OFFICIAL gate; no bypass | BLOCKED | Pending-blind closed. No skip flags. A purchase table that no *currently* approved rule grounds still ships non-DRAFT and promotes OFFICIAL. REQUIREMENTS.md already ticks DOC-07 Complete — that checkbox is not evidence. 12-08-SUMMARY claiming DOC-07 complete is not evidence. |
| AUD-03 | 12-01, 12-06 | Culvert audit pack, no K95/K98 demand, shared safety kept | SATISFIED | domain discriminator + quantities.culvert + outputs.culvert_export + earthwork golden retained. Pack structure is not the stale-rule miss; it inherits `official_blockers` and so accepted the CR-02 set. |

No orphaned Phase 12 requirement IDs. Plans claim REC-01, REC-02, REC-03, DOC-04, DOC-05, DOC-06, DOC-07, AUD-03.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
| ----------- | ----------- | -------- | --------- | ---------- | ----------------- | --------- |
| tests/test_culvert_reconcile.py | REC-01, REC-02, REC-03 | yes | 0 | no | value / behavioral | OK for rec01-03 |
| tests/test_culvert_output.py | DOC-04..07 | yes | 0 (`requires_excel` skip is host-probe helper only) | no | value / behavioral | Sentinel path covered. Stale-rule path untested. IN-02: sentinel test's release assert can be satisfied by the DRAFT-set short-circuit; official half confirmed by a separate probe this pass. |
| tests/test_audit.py | AUD-03 | yes | 0 | no | value | OK |
| tests/test_kcs_mcp.py | CLI/MCP parity | yes | 0 | no | membership | tools wrap the same ops |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 1 (no test proves D-08 / DOC-07 "current decisions" for a purchase table computed under a superseded rule) → already the FAILED truth, not merely a weak test.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/kcs_core/culvert_output.py | 1097-1126, 1240-1245 | Settled = artefact status/rows/pending; `approved_rule` result discarded after is-None | Blocker | Re-approved corrected purchase rule still builds non-DRAFT and promotes OFFICIAL. File modified since prior `verified:` (5bc5209). Probe red. Carried-forward SC5 truth. |
| src/kcs_core/culvert_reconcile.py | 893-904 | `purchase.json` has no hash of the rule table it was computed from | Blocker | Same hole; `approve_rule` cannot stale-date what was never bound. |
| src/kcs_core/culvert_output.py | 784-810 | PDF written immediately; existing path refused | Warning | Failed content check bricks `--output-export` (WR-01). Unchanged by 12-08. |
| src/kcs_core/culvert_output.py | 869-871 | DRAFT detected from oddHeader only | Warning | Banner-only workbook classified non-draft (WR-02). |
| src/kcs_core/ops.py | 1400-1446 | `op_pending` ignores reference/release | Warning | "nothing pending" while D-15 still blocks (WR-03). |
| src/kcs_core/ops.py | 3359-3362 | no `DecimalException` on propose | Warning | Unclean BVTC crashes propose (WR-04). |
| src/kcs_core/culvert_output.py | 1116 | `rows + pending` concatenation | Warning | Duplicate pending reasons on real `compute_purchase` demand rows (WR-05). |
| src/kcs_core/ops.py | 3592-3594 | docstring still says "any culvert accepted condition" | Info | IN-01. |
| tests/test_culvert_output.py | 891-1010 | Sentinel test does not isolate `official_blockers` | Info | IN-02; official half confirmed separately. |

No `TBD` / `FIXME` / `XXX` in the phase-modified core files.

### Advisory (New Scope, Unevidenced)

None. CR-02 is in-contract for SC5 / DOC-07 (the same truth that remained after 12-07) and has a reproducible op-path probe — it stays a blocker, not advisory. WR-01..WR-05 remain warnings, not newly promoted. 12-08's pending-blind gap is closed and is not re-opened as advisory.

### Decision Coverage

All 16 CONTEXT.md decisions (D-01..D-16) are substring-honored in shipped artifacts (`gsd_run query check.decision-coverage-verify` → honored 16/16, blocking false). That gate does not prove D-08's *runtime* "an order quantity that no approved rule grounds is never released" against a table computed under a superseded rule. That miss is the FAILED truth above, not a decision-coverage warning.

### Human Verification Required

None that change status. The OFFICIAL miss is programmatic. DRAFT-in-PDF text on the *intended* draft path was already observed by named Excel tests on this host in an earlier pass; 12-08 did not retouch PDF export.

### Gaps Summary

12-08 delivered the pending-set predicate it was asked for. It did not deliver "OFFICIAL only when purchase numbers are grounded by the purchase rule that is approved **now**."

Root cause is one incomplete predicate used in two places, plus a compute artefact with no binding:

1. `compute_purchase` reads the current `token_valid` purchase table and writes `purchase.json` with derived `waste_pct` / `stock_length` / `purchase_qty` and `status: ok` when every row is ok. No hash or version of the rule table is stored.
2. `approve_rule` / `op_culvert_rule_approve` re-hash `rules/purchase.json` only. Re-proposing a corrected table stale-dates the old token and issues a new one. `purchase.json` is not invalidated, deleted, or marked pending.
3. `_purchase_unsettled` walks file-level `status` and non-ok `rows`/`pending`. A table that is `ok` with empty `pending` is vacuously settled. `official_blockers` already fetches `approved_rule(..., "purchase")` and throws it away after an existence check.
4. `op_culvert_output_build` passes that empty-blocker `draft=False` into `build_purchase_workbook`, which copies the stale artefact. Release pre-check with `require_token=False` sees no purchase reason, writes the hashed token, and `promote_set` accepts the set. The audit pack uses the same `official_blockers` and classifies `accepted`.

Tests hide this by never re-approving a changed purchase rule after `compute_purchase`. The 12-08 sentinel test hides a different hole (no rule at compute time). Both are "settle without recompute."

Fix the shared helper to compare persisted decision fields with the table `approved_rule` returns now, pin it with a driver-path test that must go red until the gate holds, then re-verify. Do not drop the 12-08 pending/status reasons. Do not reintroduce `_culvert_blockers` as the workbook DRAFT flag. Do not treat Phase 13 EVAL-03 as the closure path.

---

_Verified: 2026-09-18T12:18:06Z_
_Verifier: Claude (gsd-verifier)_
