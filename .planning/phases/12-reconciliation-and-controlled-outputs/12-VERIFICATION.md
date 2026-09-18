---
phase: 12-reconciliation-and-controlled-outputs
verified: 2026-09-18T16:22:04Z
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
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-09-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-09-SUMMARY.md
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
covered_digest: "v1:sha256:2abc41b53bbfc95aa3d03bea414cb54f873ab4870c74f21bb0c0cebdec48733f"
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
    - "SC5 / DOC-07 CR-02 (string-typed): after compute_purchase under a full p1, re-propose+re-approve the same rule_id with waste_pct '10' -> '0' and no recompute, op_culvert_output_build stays paused/draft True with a DRAFT purchase stem, and op_culvert_output_release does not promote"
  gaps_remaining: []
  regressions:
    - "SC5 / DOC-07 settled path: _purchase_unsettled uses str(value or ''), so a currently-approved waste_pct JSON number 0 (legal per D-07; CLI json.loads / MCP list[dict]) never equals the persisted '0'. Recompute cannot clear it. test_doc07_driver_path_release stays green only because _purchase_ok plants strings."
gaps:
  - truth: "Engineer sees DRAFT with watermark and unresolved list inside the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0, unresolved rows are not dropped, and CLI/MCP has no path that bypasses this gate; the culvert audit pack traces every number without demanding K95/K98 fixtures"
    status: failed
    reason: "12-09 closed the string-typed CR-02 hole (named driver-path test green; helper reasons a '10' vs '0' string disagreement). The same compare is str(row.get(field) or '') == str(rule.get(field) or ''). JSON number 0 is falsy, so the rule side becomes ''. compute_purchase persists str(Decimal(0)) -> '0'. '0' != '' → the row is flagged stale. Recompute rewrites '0' again and the rule table still holds int 0, so the set never leaves DRAFT. Independent op-path probe: propose+approve p1 with waste_pct 0 (int), stock_length 6, round_step 1; compute_purchase status=ok pending=[] waste_pct='0' purchase_qty='2'; draft_blockers names the recompute sentence; op_culvert_output_build paused/draft True; compute_purchase again still blocked; official_blockers(..., require_token=False) after flipping the staged draft flag still names the recompute sentence; release paused, no accepted export.json. The 12-09 must-have 'the settled driver path still reaches OFFICIAL' is true only for the planted-string fixture, not for the documented --rules / MCP JSON-number shape. D-07 forbids defaulting a missing waste to 0 % — an explicit 0 % is a legal current decision."
    artifacts:
      - path: src/kcs_core/culvert_output.py
        issue: "_purchase_unsettled (1143-1145) compares with `or \"\"`, a falsy test. Legal waste_pct 0 / 0.0 on the approved_rule payload never string-equals the persisted '0'. File modified since prior verified: eac6e19."
      - path: tests/test_culvert_output.py
        issue: "test_doc07_driver_path_stale_purchase_rule re-approves waste_pct as the string '0'. test_doc07_driver_path_release plants _purchase_ok strings '10'/'6'. Neither body proposes a JSON number 0."
    missing:
      - "Compare None-as-empty, not falsy-as-empty, inside the shared helper (e.g. '' if value is None else str(value)) so a grounded 0 % / 0.0 equals the persisted '0'."
      - "Pin it: propose+approve a full p1 with waste_pct as JSON number 0 (the CLI json.loads / MCP shape), compute_purchase, close reference, assert draft_blockers is empty of the recompute reason and the settled build can leave DRAFT. Keep the string-typed CR-02 body red-on-HEAD-green-now."
      - "Keep the 12-08 pending/status reasons. Do not drop promote_set's default token requirement. Do not retarget the workbook DRAFT flag onto the audit accepted list."
advisory: []
unverified_prohibitions:
  - statement: "MUST NOT treat a purchase.json whose ok rows disagree with the currently-approved PURCHASE_DECISION_FIELDS as settled"
    verification: judgment
    flagged: true
    reason: "String disagreement is now unsettled (CR-02 body). Judgment-tier. The 0-deadlock is the FAILED truth, not this prohibition."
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
    reason: "test_doc07_draft_markers (oddHeader + Chua giai + de xuat/da duyet). Judgment-tier."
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
    reason: "compute_purchase missing check is `in (None, \"\")`, so 0 is grounded. The new hole is the DRAFT predicate, not a defaulted missing waste. Judgment-tier."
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
    reason: "promote_set still calls official_blockers(run_dir, export_id) with the default (culvert_output.py:1339). Judgment-tier."
  - statement: "MUST NOT change official_provenance to emit the hash field; sibling gates set it explicitly"
    verification: judgment
    flagged: true
    reason: "12-09 did not edit official_provenance. Judgment-tier."
  - statement: "MUST NOT edit src/kcs_core/audit.py, CLI, MCP, workbook layout, PDF export, or tests/golden/"
    verification: judgment
    flagged: true
    reason: "12-09 git diff on audit.py / kcs_cli / kcs_mcp / culvert_reconcile.py / takeoff.py empty; tests/golden/ diff empty. Judgment-tier."
  - statement: "MUST NOT ignore purchase pending or file-level status when deciding DRAFT vs OFFICIAL"
    verification: judgment
    flagged: true
    reason: "12-08 implemented this; test_doc07_driver_path_pending_purchase_sentinel and test_doc07_release_pending_purchase_group passed this pass. Judgment-tier, still flagged, not a silent pass."
---

# Phase 12: Reconciliation and Controlled Outputs Verification Report

**Phase Goal:** Kỹ sư nhận bảng đối chiếu trung thực giữa BVTC và bóc tách theo từng dòng, xuất bảng khối lượng, đối chiếu và vật tư/đặt hàng ra Excel/PDF có nguồn, công thức và quyết định duyệt, với cổng DRAFT/OFFICIAL chặn bản chính thức khi còn vấn đề chưa giải, và audit pack cho phép truy từng số về nguồn.

**Verified:** 2026-09-18T16:22:04Z
**Status:** gaps_found
**Re-verification:** Yes — after 12-09 gap closure. Previous report (2026-09-18T12:18:06Z) is rewritten here.

## Goal Achievement

12-09 closed the carried-forward **string-typed** CR-02 hole. `_purchase_unsettled(purchase, current_table)` is shared by `draft_blockers` and `official_blockers`. Both callers thread `approved_rule(run_dir, "purchase")`. `test_doc07_driver_path_stale_purchase_rule` passed: compute under a full p1 (`waste_pct "10"`, `purchase_qty "2"`), re-approve the same `rule_id` with `waste_pct "0"`, no recompute, build `paused`/`draft True`, release does not promote. The 12-08 sentinel and the planted-string settled path (`test_doc07_driver_path_release`) stay green. `promote_set` still calls `official_blockers(run_dir, export_id)` with the default token requirement. CLI/MCP still have no skip/force option. Goldens are untouched. 12-09 did not edit `ops.py`, `audit.py`, CLI, MCP, `culvert_reconcile.py`, or `takeoff.py`.

That is not the phase goal. DOC-07 and SC5 require OFFICIAL when the mandatory scope has **current** decisions. `_purchase_unsettled` compares with `str(value or "")`. JSON number `0` is a legal explicit waste (D-07 forbids *defaulting a missing* waste to 0 %, not *recording* 0 %). `op_culvert_rule_propose` persists `--rules` / MCP `list[dict]` as given (`json.loads` / JSON-RPC numbers stay ints). `compute_purchase` writes `str(Decimal(0))` → `"0"`. `"0" != ""` → the helper claims the table was computed under a different rule. Recompute cannot clear it. 12-REVIEW WR-06 is **CONFIRMED** against the source and a live op-path probe that used the real propose/approve/compute/build/release ops. A green `test_doc07_driver_path_release` is not evidence for this input: `_purchase_ok` plants strings `"10"` / `"6"`.

Do not defer to Phase 13. EVAL-03 consumes OFFICIAL; it does not bind `0` to `"0"`.

### Previously recorded gap (CR-02 string-typed stale rule) — CLOSED

The 2026-09-18T12:18:06Z remaining gap named three missing items: cross-check persisted ok rows against the currently-approved `PURCHASE_DECISION_FIELDS`; pin it with a compute-then-re-approve driver-path test; keep 12-08 pending/status and `promote_set`'s token requirement.

| Missing item (prior report) | This tree |
| --- | --- |
| Cross-check ok rows vs current table | `_purchase_unsettled(purchase, current_table)` (`culvert_output.py:1097-1155`). `draft_blockers:1180` and `official_blockers:1287` pass `approved_rule(..., "purchase")`. String `"10"` vs `"0"` is unsettled. |
| Driver-path stale-rule test | `test_doc07_driver_path_stale_purchase_rule` passed (re-approves the string `"0"`). |
| Do not weaken token / do not retarget DRAFT onto the audit list | `promote_set:1339` still `official_blockers(run_dir, export_id)`. `ops.py:3600` still takes draft from `draft_blockers`. 12-09 did not edit `ops.py`. |

### 12-REVIEW WR-06 — CONFIRMED (blocks SC5 / DOC-07 settled path)

Not trusted from the review text. Reproduced this pass through documented ops, not a planted `purchase.json`:

1. `op_culvert_rule_propose` / `op_culvert_rule_approve` `--kind purchase` with `p1: C30 waste_pct 0` (**int**), `stock_length 6`, `ROUND_UP`, `round_step 1`. Stored `rules/purchase.json` keeps `waste_pct: 0` (type `int`) — `takeoff._write` is `json.dumps` of the caller list as given.
2. `compute_purchase` → `status=ok`, one row `waste_pct: "0"`, `purchase_qty: "2"`, `pending: []`. Missing-field check is `rule.get(f) in (None, "")`, so `0` is grounded, not pending.
3. Closed current `culvert_reference` (same plant the 12-09 body uses).
4. `draft_blockers(run_dir)` is nonempty: `"was computed under a different purchase rule table... recompute with kcs culvert --purchase-compute"`.
5. `op_culvert_output_build` → `status=paused`, `draft=True`.
6. `compute_purchase` **again** → still `waste_pct: "0"`, still the same blocker. The reason text names a command that cannot make the set leave DRAFT.
7. Host-fake PDFs recorded with `draft=False` so the DRAFT-set short-circuit cannot answer for `official_blockers`. `official_blockers(..., require_token=False)` still names the recompute sentence.
8. `op_culvert_output_release` → `status=paused`. Accepted `export.json` absent.

The string-typed twin of the same fixture (`waste_pct: "0"`) **does** settle: `draft_blockers == []`, `build status=ok`, `draft=False`. That is why the 12-09 bodies are green and why they do not prove the settled path for the documented JSON-number input.

Unit matrix on `_purchase_unsettled` (expect_stale → got_stale):

| Case | expect unsettled | got | Pass |
| --- | --- | --- | --- |
| string `"10"` vs `"10"` | no | no | yes |
| string `"10"` vs `"0"` (CR-02) | yes | yes | yes |
| persisted `"0"` vs rule int `0` | no | **yes** | **no** |
| persisted `"0"` vs rule float `0.0` | no | **yes** | **no** |
| persisted `"0"` vs rule `False` | no | **yes** | **no** |
| persisted `"0"` vs rule `""` / `None` | yes | yes | yes |
| both sides int `0` | no | no | coincidental (`"" == ""`) |
| both sides string `"0"` | no | no | yes |
| missing `rule_id` | yes | yes | yes |
| `stock_length` int `6` vs str `"6"` | no | no | yes (6 is truthy) |

The production hole is `waste_pct` JSON number `0` / `0.0`. `stock_length 0` and `round_step 0` never produce an `ok` row (`_quantize_purchase` refuses a zero step). Non-zero ints still match because they are truthy (`str(6 or "") == "6"`). `False` is the same `or ""` hole; it is not a documented purchase-field shape. `""` / `None` correctly stay unsettled.

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Engineer reconciles BVTC against takeoff by component/material/unit/scope and sees both sides, the difference, and each row's status — not just a final total, and no auto-picking the closest number (REC-01, D-01) | VERIFIED | Regression: `test_rec01_two_sides_difference_status`, `test_rec01_pair_proposal`, `test_rec01_missing_side_is_none` passed. |
| 2 | Engineer records a decision and justification for each conflict; adjustment is separated from measured geometry; unresolved stay visible; no fudge-to-match (REC-02, D-03, D-04) | VERIFIED | Regression: `test_rec02_adjustment_isolated` passed. |
| 3 | Engineer closes the versioned culvert reference set after approving source/scope/rules/decisions, with expected traceable to row/cell/page; golden tests use that set; `_Chuan.xlsx`, purchase numbers, or unresolved conflicts are never authority (REC-03, D-13, D-15 step 1) | VERIFIED | Regression: `test_rec03_not_filename_authority` passed. |
| 4 | Engineer exports a NEW XLSX quantity+reconcile workbook and a separate purchase workbook, then PDF via Excel COM preserving print areas; sources and accepted outputs are not overwritten; purchase numbers do not replace design/takeoff (DOC-04, DOC-05, DOC-06, D-09..D-12) | VERIFIED | Regression: `test_doc04_quantity_workbook`, `test_doc04_purchase_workbook`, `test_doc06_no_xlsm_save` passed. |
| 5 | Engineer sees DRAFT watermark and unresolved list INSIDE the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0; unresolved rows are not dropped; CLI/MCP has no path that bypasses this gate; culvert audit pack traces every number without demanding K95/K98 fixtures but keeps shared safety checks (DOC-07, AUD-03, D-14, D-15, D-16) | FAILED | String-typed CR-02 closed. Pending-sentinel, DRAFT-in-document, missing-as-null, no skip flags, planted-string OFFICIAL, and the culvert audit pack **are** present (see supporting rows). A currently-approved `waste_pct: 0` (JSON number) never leaves DRAFT and cannot promote OFFICIAL, including after recompute. Independently reproduced; see WR-06 above. |

**Score:** 4/5 truths verified (0 present, behavior-unverified)

Supporting plan-level checks (not extra score rows; they do not salvage SC5):

| Item | Status | Evidence |
| --- | --- | --- |
| 12-09 string-typed stale rule keeps DRAFT and blocks OFFICIAL | closed | `test_doc07_driver_path_stale_purchase_rule` passed. |
| 12-08 pending-only sentinel keeps DRAFT and blocks OFFICIAL | closed | `test_doc07_driver_path_pending_purchase_sentinel` passed. |
| Pending purchase row inside `rows` still blocks release | present | `test_doc07_release_pending_purchase_group` passed. |
| Planted-string settled path reaches OFFICIAL | present, fixture-only | `test_doc07_driver_path_release` passed. `_purchase_ok` writes `"10"` / `"6"`; `_driver_run` / `_releasable_run` p1 dicts were widened to the same strings. Does not exercise JSON number `0`. |
| Legal JSON-number 0 % current table reaches OFFICIAL | **failed** | Op-path probe: build `paused`/`draft True`; recompute still blocked; release `paused`. |
| DRAFT markers inside workbook (oddHeader, banner, Chưa giải), not filename-only | present when `draft=True` | `test_doc07_draft_markers` in the suite. |
| Missing side is JSON null / Excel None, never 0 | present | `test_rec01_missing_side_is_none` passed. |
| No skip/force on culvert CLI or MCP | present | `test_doc07_no_bypass` passed. Dossier `--draft` is a different subparser and forces DRAFT, not OFFICIAL. |
| Whole-set `promote_set` all-or-nothing, by export_id, never mtime | present | `promote_set:1339` still default `require_token=True`. Automated `verify.key-links` missed the same-file call; the call is in source. |
| Fail-closed missing hash field | present | `test_doc07_token_valid_missing_hash` in the suite. |
| Two-step: `culvert_reference` does not license release | present | `test_doc07_two_step` passed. |
| Unresolved quantity rows still build DRAFT | present | `test_doc07_official_gate` passed. |
| Culvert audit pack traces + domain discriminator; earthwork golden retained | present | `test_aud03_culvert_domain_skips_golden`, `test_aud03_culvert_accepted` passed. `tests/golden/` git diff empty. |
| CLI/MCP wrap the same ops | present | `kcs_cli/main.py`, `kcs_mcp/server.py` `culvert_output_build` / `culvert_output_release`. MCP `culvert_rule_propose(rules: list[dict])` is the JSON-number path. |
| 12-09 backstop: stale re-approve keeps DRAFT | evidenced | Named driver-path test. Not the 0-deadlock. |
| 12-09 backstop: 12-01..12-08 work not rebuilt | evidenced | git diff empty on ops/audit/CLI/MCP/reconcile/takeoff; named rec01/rec02/rec03/doc04/doc06/aud03 tests passed. |

### Code Review Findings (12-REVIEW.md)

Independently verified against source + live probes. Not trusted from the review text.

| ID | Review claim | Verifier result |
| --- | --- | --- |
| Prior CR-01 (deadlock) | CLI/MCP cannot promote OFFICIAL | CLOSED (12-07). Driver-path test green on planted strings. |
| Prior CR-02 (hashless token) | Release op writes no `summary_hash` | CLOSED (12-07). |
| 12-08 CR-01 (pending-blind predicates) | `draft_blockers` / `official_blockers` ignore `pending` and file `status` | CLOSED. Helper + named tests. |
| 12-09 CR-02 (stale purchase vs current rule, string fields) | `_purchase_unsettled` settles from the artefact alone | **CLOSED for string-typed fields.** Named test green. |
| **12-REVIEW WR-06 (`or ""` treats numeric 0 as missing)** | Grounded 0 % never string-equals persisted `"0"`; recompute cannot clear | **CONFIRMED. Blocker.** Live probe deadlocked a current int-`0` table. File modified since prior `verified:` (eac6e19). |
| WR-01 (PDF not all-or-nothing) | prior WR-02 | CONFIRMED in source (`export_workbooks_pdf` writes each PDF immediately). Warning. Unchanged by 12-09. |
| WR-02 (`content_check` oddHeader-only) | prior WR-05 | CONFIRMED (`culvert_output.py:867-871`). Warning. Unchanged by 12-09. |
| WR-03 (`op_pending` ok while D-15 blocks) | prior WR-06 | CONFIRMED (`ops.py` lists reconcile groups). Warning. Out of 12-09 file list. |
| WR-04 (unclean BVTC → `InvalidOperation`) | prior WR-04 | CONFIRMED in source. Warning. Out of 12-09 file list. |
| WR-05 (pending reasons duplicated) | concatenation at `:1121` | CONFIRMED. Warning — fail-closed, inflated count. 12-09 field loop walks `ok` rows only. |
| IN-02 | neither driver-path test isolates `official_blockers` | CONFIRMED as a test hole. Official half of the 0-deadlock confirmed this pass by forcing `draft=False` on `record_export`. |
| IN-03 | writer default remains `draft = bool(pending)` | CONFIRMED (`:721-722`). Not reachable through the build op. Info. |
| IN-04 | dead `or` fallback in `promote_set` audit message | CONFIRMED in source. Info. |
| IN-05 | missing `rule_id` unpinned; material/unit not in compare | CONFIRMED. Unit matrix: missing `rule_id` *does* unsettle. Adding `material`/`unit` is a product decision, not this gap. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/culvert_reconcile.py` | ReconcileError, propose_rows, apply_adjustment, approve_group, compute_purchase, close_reference, verify_reference | VERIFIED (files) | Substantive. `PURCHASE_DECISION_FIELDS` missing check treats `0` as present. `compute_purchase` stringifies via `str(Decimal)`. Untouched by 12-09. |
| `src/kcs_core/culvert_output.py` | OutputError, builders, `_purchase_unsettled`, draft_blockers, official_blockers, promote_set | VERIFIED (files) / HOLLOW on JSON-number 0 | String-typed current-rule binding is wired. Helper over-fires on falsy-but-present `0` / `0.0`. |
| `src/kcs_core/ops.py` | op_culvert_reconcile_*, purchase_compute, rule_propose/approve, reference_*, output_build/export/release | VERIFIED (exists, wired) | `_takeoff_json` is `json.loads` — numbers stay ints. Build op takes draft from `draft_blockers`. Untouched by 12-09. |
| `src/kcs_core/profile.py` | `token_valid` dict path fail-closed | VERIFIED | Unchanged. |
| `src/kcs_core/audit.py` | `_run_domain`, `_culvert_blockers`, culvert keys | VERIFIED | `_culvert_blockers` delegates to `official_blockers`, so it inherits the 0-deadlock. Untouched by 12-09. |
| `src/kcs_core/takeoff.py` | `approve_rule` hashes the stored table; `propose_rule` persists as given | VERIFIED | `json.dumps` preserves int `0`. Untouched by 12-09. |
| `src/kcs_cli/main.py` | `--output-build` / `--output-release` | VERIFIED | `--rules` is a JSON string. No skip flag. |
| `src/kcs_mcp/server.py` | typed tools wrapping one op each | VERIFIED | `culvert_rule_propose(..., rules: list[dict] \| None)` — JSON-RPC numbers stay ints. |
| `tests/test_culvert_output.py` | stale-rule driver path + 12-07 settled path + 12-08 sentinel | VERIFIED as files; JSON-number 0 untested | `test_doc07_driver_path_stale_purchase_rule` present and green. No body proposes `waste_pct: 0` as a number. |

`gsd_run query verify.artifacts` on 12-09-PLAN: 2/2 passed (existence/pattern only — does not prove the compare is correct for 0).

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| `culvert_output.py` | `culvert_reconcile.py` | `_purchase_unsettled` imports `PURCHASE_DECISION_FIELDS` and compares ok rows to the approved_rule payload | WIRED | Pattern found. Compare is wrong for falsy numbers. |
| `ops.py` | `culvert_output.py` | build draft flag from `draft_blockers` | WIRED | Unchanged; 12-09 did not retouch ops.py. |
| `culvert_output.py` | `culvert_output.py` | `promote_set` → `official_blockers(run_dir, export_id)` default token | WIRED | Line 1339. Automated `verify.key-links` reported false (same-file pattern miss); the call is present with the default. |
| `culvert_reconcile.py` | `takeoff.py` | copies `qty_native`; never calls `compute` | WIRED | Unchanged. |
| `kcs_mcp/server.py` | `ops.py` | each tool wraps one op | WIRED | MCP number path is the 0-deadlock input. |
| `kcs_cli/main.py` | `ops.py` | `--output-build` / `--output-release` | WIRED | |
| `culvert_output.py` | `office.py` | `export_pdf` only | WIRED | |
| `ops.py` | `takeoff.py` | `op_culvert_rule_approve` → `approve_rule` → ledger only | WIRED | Persists JSON numbers as given. |
| `audit.py` | `culvert_output.py` | `_culvert_blockers` → `official_blockers` | WIRED | Pack agrees with the hole. |
| `audit.py` | `golden_gate.py` | culvert path never calls `assert_official_writable` | WIRED | `tests/golden/` untouched. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| quantity workbook Đối chiếu | BVTC / takeoff / difference | `run/culvert/reconcile/rows.json` (copied) | yes | FLOWING |
| quantity workbook | missing side | `_cell(None)` → openpyxl None | null, not 0 | FLOWING |
| purchase workbook Vật tư | purchase_qty / waste / stock | `purchase.json["rows"]` copied verbatim | yes | FLOWING |
| purchase workbook Chưa giải | pending sentinel | `purchase.json["pending"]` | yes | FLOWING |
| DRAFT marker | oddHeader + banner | written when op `draft=True` | applied on string-stale and on legal JSON 0 | FLOWING — including the case that must not (legal 0 %) |
| OFFICIAL accepted set | six files under `run/culvert/output/<export_id>/` | `promote_set` after op-written token | yes on planted-string path; **refused** on legal JSON 0 | FLOWING on the fixture; DISCONNECTED from a current int-`0` table |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| 12-09 string-typed stale-rule driver path | `pytest tests/test_culvert_output.py::test_doc07_driver_path_stale_purchase_rule` plus 12-07/12-08 DOC-07 bodies | 17 named tests passed this pass (stale, sentinel, release, pending-group, official_gate, no_bypass, two_step, rec01 x3, rec02, rec03, doc04 x2, doc06_no_xlsm, aud03 x2) | PASS (string CR-02 closed; planted-string settled path green) |
| Helper compare matrix | direct `_purchase_unsettled` on `"0"` vs `0` / `0.0` / `False` / `""` / `None` | int `0` and float `0.0` flagged stale; string `"0"` vs `"0"` settled; `"10"` vs `"0"` stale | FAIL on legal 0 / 0.0 |
| Legal JSON-number 0 % op path | real `op_culvert_rule_propose/approve` with `waste_pct=0` (int) → `compute_purchase` → `draft_blockers` / `op_culvert_output_build` → recompute → `official_blockers(require_token=False)` with staged `draft=False` → `op_culvert_output_release` | stored type `int`; row `"0"`; build `paused`/`draft True`; recompute still blocked; official half still names recompute; release `paused`; no accepted set | FAIL |
| String `"0"` twin of that fixture | same ops with `waste_pct="0"` | `draft_blockers []`; build `ok`/`draft False` | PASS (proves the hole is the falsy test, not 0 % as a quantity) |
| `tests/golden/` regression | `git diff --stat -- tests/golden/` | empty | PASS |

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | no `scripts/*/tests/probe-*.sh` declared for this phase | skipped | SKIP |

No phase-declared probe scripts. The JSON-number 0 Python probe above is the Step 7b evidence for SC5.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| REC-01 | 12-01, 12-02 | Two-sided identity reconcile | SATISFIED | named rec01 tests, regression this pass |
| REC-02 | 12-02 | Isolated adjustment + group approve + unresolved visible | SATISFIED | named rec02 tests. WR-04 unclean-crash remains a robustness warning. |
| REC-03 | 12-04 | Versioned reference set | SATISFIED | named rec03 tests; close does not write `culvert_release` |
| DOC-04 | 12-05 | Quantity+reconcile XLSX | SATISFIED | test_doc04_quantity_workbook |
| DOC-05 | 12-03, 12-05 | Purchase table from approved basis | SATISFIED | RULE_KINDS + compute_purchase + purchase workbook. Survey never invents defaults. A grounded 0 % *computes*. The OFFICIAL hole is DOC-07 (current-decision binding), not a missing purchase writer. |
| DOC-06 | 12-01, 12-05 | PDF via Excel COM, print areas, content check | SATISFIED | host probe + export path unchanged by 12-09 |
| DOC-07 | 12-01, 12-05, 12-06, 12-07, 12-08, 12-09 | DRAFT in-document; OFFICIAL gate; no bypass | BLOCKED | String-typed CR-02 closed. No skip flags. A currently-approved JSON-number 0 % waste table never leaves DRAFT and cannot promote OFFICIAL, including after recompute. REQUIREMENTS.md already ticks DOC-07 Complete — that checkbox is not evidence. 12-09-SUMMARY claiming DOC-07 complete is not evidence. |
| AUD-03 | 12-01, 12-06 | Culvert audit pack, no K95/K98 demand, shared safety kept | SATISFIED | domain discriminator + quantities.culvert + outputs.culvert_export + earthwork golden retained. Pack structure is not the 0-miss; it inherits `official_blockers`. |

No orphaned Phase 12 requirement IDs. Plans claim REC-01, REC-02, REC-03, DOC-04, DOC-05, DOC-06, DOC-07, AUD-03.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
| ----------- | ----------- | -------- | --------- | ---------- | ----------------- | --------- |
| tests/test_culvert_reconcile.py | REC-01, REC-02, REC-03 | yes | 0 | no | value / behavioral | OK for rec01-03 |
| tests/test_culvert_output.py | DOC-04..07 | yes | 0 (`requires_excel` skip is host-probe helper only) | no | value / behavioral | String-typed stale path covered. JSON-number 0 untested. IN-02: stale test's release assert can be satisfied by the DRAFT-set short-circuit; official half of the 0-deadlock confirmed by a separate probe this pass. |
| tests/test_audit.py | AUD-03 | yes | 0 | no | value | OK |
| tests/test_kcs_mcp.py | CLI/MCP parity | yes | 0 | no | membership | tools wrap the same ops |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 1 (no test proves D-08 / DOC-07 "current decisions" for a purchase table whose `waste_pct` is the JSON number `0`) → already the FAILED truth, not merely a weak test.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/kcs_core/culvert_output.py | 1143-1145 | `str(row.get(field) or "") == str(rule.get(field) or "")` | Blocker | Legal JSON-number 0 % never equals persisted `"0"`. File modified since prior `verified:` (eac6e19). Probe red. Carried-forward SC5 truth. |
| tests/test_culvert_output.py | 1126-1137, 1156, 210-244 | Stale body and `_purchase_ok` plant strings only | Blocker | Same hole; the named tests cannot go red on int `0`. |
| src/kcs_core/culvert_output.py | 784-810 | PDF written immediately; existing path refused | Warning | Failed content check bricks `--output-export` (WR-01). Unchanged by 12-09. |
| src/kcs_core/culvert_output.py | 867-871 | DRAFT detected from oddHeader only | Warning | Banner-only workbook classified non-draft (WR-02). |
| src/kcs_core/ops.py | 1400-1446 | `op_pending` ignores reference/release | Warning | "nothing pending" while D-15 still blocks (WR-03). |
| src/kcs_core/ops.py | 3359-3362 | no `DecimalException` on propose | Warning | Unclean BVTC crashes propose (WR-04). |
| src/kcs_core/culvert_output.py | 1121 | `rows + pending` concatenation | Warning | Duplicate pending reasons on real `compute_purchase` demand rows (WR-05). |
| src/kcs_core/culvert_output.py | 721-722 | writer default `draft = bool(pending)` | Info | IN-03. |
| src/kcs_core/culvert_output.py | 1369-1371 | dead `or` fallback | Info | IN-04. |

No `TBD` / `FIXME` / `XXX` in the phase-modified core files.

### Advisory (New Scope, Unevidenced)

None. WR-06 is in-contract for SC5 / DOC-07 (the same truth that remained after 12-08, now failing for a new reason introduced by the 12-09 compare) and has a reproducible op-path probe — it stays a blocker, not advisory. WR-01..WR-05 remain warnings, not newly promoted. 12-09's string-typed CR-02 gap is closed and is not re-opened as advisory.

### Decision Coverage

All 16 CONTEXT.md decisions (D-01..D-16) are substring-honored in shipped artifacts (`gsd_run query check.decision-coverage-verify` → honored 16/16, blocking false). That gate does not prove D-08's *runtime* "an order quantity that no approved rule grounds is never released" against a table whose current rule holds JSON number `0`. That miss is the FAILED truth above, not a decision-coverage warning. D-07 (do not default missing waste to 0 %) is honored at compute time and broken at the DRAFT predicate: an explicit 0 % is treated as a *different* table.

### Human Verification Required

None that change status. The OFFICIAL miss is programmatic. 12-09 PLAN has no `<human-check>` blocks.

### Gaps Summary

12-09 delivered the string-typed stale-rule predicate it was asked for. It did not deliver "OFFICIAL when purchase numbers are grounded by the purchase rule that is approved **now**" for every legal value of `PURCHASE_DECISION_FIELDS`.

Root cause is one compare used in two places:

1. `propose_rule` / `op_culvert_rule_propose` persist caller JSON as given. CLI `--rules` is `json.loads`; MCP `rules` is `list[dict]`. `waste_pct: 0` stays int `0`.
2. `compute_purchase` treats `0` as present (`not in (None, "")`), computes, and writes `waste_pct: "0"`.
3. `_purchase_unsettled` does `str(row.get(field) or "") == str(rule.get(field) or "")`. `0 or ""` is `""`. `"0" != ""`.
4. The reason tells the engineer to `--purchase-compute`. That rewrites `"0"` and cannot match int `0`. The set never leaves DRAFT. `official_blockers` uses the same helper, so release stays paused even with the staged `draft` flag cleared.
5. Tests hide this by planting and re-approving **strings**. 12-09 PLAN itself prescribed `str(row.get(f) or "")` — the executor followed the plan. The plan was wrong about falsy-but-present values. 12-09-SUMMARY claiming DOC-07 complete is not evidence.

The string-typed CR-02 body must stay. Fix the shared helper to treat only `None` as empty, pin JSON number `0` on the real propose/approve/compute/build path, then re-verify. Do not drop the 12-08 pending/status reasons. Do not reintroduce `_culvert_blockers` as the workbook DRAFT flag. Do not treat Phase 13 EVAL-03 as the closure path.

---

_Verified: 2026-09-18T16:22:04Z_
_Verifier: Claude (gsd-verifier)_
