---
phase: 12-reconciliation-and-controlled-outputs
verified: 2026-09-19T03:12:00Z
status: passed
score: 5/5 must-haves verified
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
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-10-PLAN.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-10-SUMMARY.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-CONTEXT.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-PATTERNS.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-RESEARCH.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-REVIEW.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-SECURITY.md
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
covered_digest: "v1:sha256:deae40d6c1164adce1bc9b705dc6195590986cb7593ac42fd3b7c3c51b514c9e"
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
    - "SC5 / DOC-07 WR-06: a currently-approved purchase table whose waste_pct is JSON number 0 (CLI json.loads / MCP list[dict]) now leaves DRAFT and promotes OFFICIAL; _purchase_unsettled treats only None as empty and Decimal-equals 0 / 0.0 to the persisted string 0"
    - "SC5 / DOC-07 CR-02 (string-typed) remains closed: re-approve waste_pct '10' -> '0' without recompute still keeps DRAFT and blocks OFFICIAL"
  gaps_remaining: []
  regressions: []
advisory: []
unverified_prohibitions:
  - statement: "MUST NOT treat a grounded JSON number 0 or 0.0 as empty when comparing PURCHASE_DECISION_FIELDS"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. _agrees uses None-as-empty plus Decimal equality. test_doc07_driver_path_json_number_zero and test_doc07_purchase_field_compare_is_none_as_empty passed. Judgment-tier."
  - statement: "MUST NOT default missing waste to 0 percent, missing stock to a length, or missing round to ROUND_UP"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. compute_purchase missing check is `in (None, \"\")`; 0 is grounded, None/\"\" stay pending. Judgment-tier."
  - statement: "MUST NOT treat a purchase.json whose ok rows disagree with the currently-approved PURCHASE_DECISION_FIELDS as settled"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_doc07_driver_path_stale_purchase_rule passed (string '10' vs '0'). Judgment-tier."
  - statement: "MUST NOT ignore purchase pending or file-level status when deciding DRAFT vs OFFICIAL"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_doc07_driver_path_pending_purchase_sentinel and test_doc07_release_pending_purchase_group passed. Judgment-tier."
  - statement: "MUST NOT use the audit-pack accepted list as the workbook DRAFT predicate"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. op_culvert_output_build sets draft from draft_blockers (ops.py:3600-3603). 12-10 did not edit ops.py. Judgment-tier."
  - statement: "MUST NOT require the culvert_release token in the release op pre-check before write_approvals"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. official_blockers(..., require_token=False) on the pre-check only (ops.py:3747). Judgment-tier."
  - statement: "MUST NOT drop the token requirement from promote_set"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. promote_set still calls official_blockers(run_dir, export_id) with the default (culvert_output.py:1364). Judgment-tier."
  - statement: "MUST NOT treat a closed culvert_reference as a release license"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_doc07_two_step passed. Judgment-tier."
  - statement: "MUST NOT add a skip-gate parser option on CLI or MCP"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_doc07_no_bypass passed. Judgment-tier."
  - statement: "MUST NOT change official_provenance to emit the hash field; sibling gates set it explicitly"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. 12-10 did not edit official_provenance. culvert_output.py has no official_provenance symbol. Judgment-tier."
  - statement: "MUST NOT edit src/kcs_core/audit.py, CLI, MCP, workbook layout, PDF export, or tests/golden/"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. git log since prior verified touches only culvert_output.py and test_culvert_output.py; git diff --stat on the forbidden paths and tests/golden/ empty. Judgment-tier."
  - statement: "MUST NOT treat a close numeric value as a pairing key, or a _Chuan-style filename as pairing authority"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_rec01_pair_proposal and test_rec03_not_filename_authority passed. Judgment-tier."
  - statement: "MUST NOT coerce a missing BVTC or takeoff side into a computed zero"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_rec01_missing_side_is_none passed; _cell(None) stays None. Judgment-tier."
  - statement: "MUST NOT import the earthwork remaining-row type, AEA, or the earthwork report-cell profile into culvert_reconcile.py or culvert_output.py"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. No GoldenProfile / compute_aea / assert_official_writable imports in those modules. Judgment-tier."
  - statement: "MUST NOT demand K95/K98 fixtures of a culvert-only run, and MUST NOT delete the earthwork golden blocker"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_aud03_culvert_domain_skips_golden passed; tests/golden/ git diff empty. Judgment-tier."
  - statement: "MUST NOT implement DRAFT as a filename stem only"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_doc07_draft_markers passed (oddHeader + Chua giai + de xuat/da duyet). Judgment-tier."
  - statement: "MUST NOT overwrite a source or an existing output path; MUST NOT save a .xlsm"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. test_doc06_no_xlsm_save passed; _refuse_target refuses .xlsm and existing paths. Judgment-tier."
  - statement: "MUST NOT select staging by newest-file mtime"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. culvert_output.py has no st_mtime; selection is by export_id. Judgment-tier."
  - statement: "MUST NOT expand the purchase-field compare to treat boolean False as a documented purchase value"
    verification: judgment
    flagged: true
    reason: "unverified-prohibition — human review recommended. Autonomous LLM-judge: honored. Independent helper probe: False vs persisted '0' is unsettled (no boolean branch). Judgment-tier."
---

# Phase 12: Reconciliation and Controlled Outputs Verification Report

**Phase Goal:** Kỹ sư nhận bảng đối chiếu trung thực giữa BVTC và bóc tách theo từng dòng, xuất bảng khối lượng, đối chiếu và vật tư/đặt hàng ra Excel/PDF có nguồn, công thức và quyết định duyệt, với cổng DRAFT/OFFICIAL chặn bản chính thức khi còn vấn đề chưa giải, và audit pack cho phép truy từng số về nguồn.

**Verified:** 2026-09-19T03:12:00Z
**Status:** passed
**Re-verification:** Yes — after 12-10 gap closure. Previous report (2026-09-18T16:22:04Z, status gaps_found, score 4/5) is rewritten here.

## Goal Achievement

12-10 closed the carried-forward SC5 / DOC-07 WR-06 hole. `_purchase_unsettled` no longer compares with `str(value or "")`. Nested `_agrees` maps only `None` to empty text, otherwise `str(value)`, then Decimal-equality when both texts parse. `draft_blockers` and `official_blockers` still share that helper and still pass `approved_rule(..., "purchase")`.

This pass did not trust 12-10-SUMMARY. Source, an independent helper matrix, and named tests were re-run.

Carried-forward gap, independently re-checked:

1. `_agrees` at `culvert_output.py:1144-1157`: `left = "" if persisted is None else str(persisted)` (same for current). `"0"` vs int `0` agrees as text. `"0"` vs float `0.0` agrees via `Decimal`. `"0"` vs `None` / `""` / `"10"` disagrees.
2. `test_doc07_driver_path_json_number_zero` proposes `waste_pct: 0` (integer, not the string `"0"`), asserts the stored rule table still holds `int`, `compute_purchase` writes `waste_pct "0"` / `purchase_qty "2"` / `pending []`, `draft_blockers` has no recompute reason, build is `ok` / `draft False` / non-DRAFT stem, host-faked PDFs recorded with the envelope's own draft flag, release is `ok` with accepted `export.json`. Passed this pass. Does not call `_purchase_ok`.
3. Independent `_purchase_unsettled` probe (not the test file): int `0` / float `0.0` / string `"0"` settle against persisted `"0"`; `None` / `""` / `"10"` / `False` stay unsettled.
4. String-typed CR-02 still red on disagreement: `test_doc07_driver_path_stale_purchase_rule` passed (re-approves string `"0"` over a table computed at `"10"`, no recompute, build paused/draft True, release does not promote).
5. 12-08 pending/status still pauses: `test_doc07_driver_path_pending_purchase_sentinel` and `test_doc07_release_pending_purchase_group` passed.
6. Planted-string settled path still releases: `test_doc07_driver_path_release` passed.
7. `promote_set` still calls `official_blockers(run_dir, export_id)` at line 1364 (default token). `op_culvert_output_build` still takes draft from `draft_blockers` (ops.py:3600-3603). 12-10 git log on ops/audit/CLI/MCP/reconcile/takeoff/golden is empty.

Do not defer this to Phase 13. EVAL-03 consumes OFFICIAL; it does not bind JSON number `0` to persisted `"0"`.

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Engineer reconciles BVTC against takeoff by component/material/unit/scope and sees both sides, the difference, and each row's status — not just a final total, and no auto-picking the closest number (REC-01, D-01) | VERIFIED | Regression: `test_rec01_two_sides_difference_status`, `test_rec01_pair_proposal`, `test_rec01_missing_side_is_none` passed this pass. |
| 2 | Engineer records a decision and justification for each conflict; adjustment is separated from measured geometry; unresolved stay visible; no fudge-to-match (REC-02, D-03, D-04) | VERIFIED | Regression: `test_rec02_adjustment_isolated` passed this pass. |
| 3 | Engineer closes the versioned culvert reference set after approving source/scope/rules/decisions, with expected traceable to row/cell/page; golden tests use that set; `_Chuan.xlsx`, purchase numbers, or unresolved conflicts are never authority (REC-03, D-13, D-15 step 1) | VERIFIED | Regression: `test_rec03_not_filename_authority` passed this pass. |
| 4 | Engineer exports a NEW XLSX quantity+reconcile workbook and a separate purchase workbook, then PDF via Excel COM preserving print areas; sources and accepted outputs are not overwritten; purchase numbers do not replace design/takeoff (DOC-04, DOC-05, DOC-06, D-09..D-12) | VERIFIED | Regression: `test_doc04_quantity_workbook`, `test_doc04_purchase_workbook`, `test_doc06_no_xlsm_save` passed this pass. |
| 5 | Engineer sees DRAFT watermark and unresolved list INSIDE the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0; unresolved rows are not dropped; CLI/MCP has no path that bypasses this gate; culvert audit pack traces every number without demanding K95/K98 fixtures but keeps shared safety checks (DOC-07, AUD-03, D-14, D-15, D-16) | VERIFIED | Named driver-path test `test_doc07_driver_path_json_number_zero` passed: propose+approve int `0`, compute, build non-DRAFT, release promotes. Helper matrix and independent probe agree. String CR-02, pending sentinel, DRAFT-in-document, missing-as-null, no skip flags, and culvert audit pack still green (see supporting rows). |

**Score:** 5/5 truths verified (0 present, behavior-unverified)

12-10 backstop truths (not extra score rows; they support SC5 / DOC-07):

| Item | Status | Evidence |
| --- | --- | --- |
| Currently-approved JSON-number 0 % table leaves DRAFT and promotes OFFICIAL on the shared op path | evidenced | `test_doc07_driver_path_json_number_zero` passed. Directly observed: stored type `int`, row `"0"`, build `ok`/`draft False`, release `ok`, accepted `export.json`. |
| REC-01..REC-03, DOC-04..DOC-06, AUD-03 stay on 12-01..12-09; this plan does not rebuild workbooks/PDF/purchase rules/audit pack | evidenced | Named rec01/rec02/rec03/doc04/doc06/aud03 tests passed. git log since prior `verified:` on ops/audit/CLI/MCP/reconcile/takeoff empty. |
| Unclassified edge-probe rows stay owned by 12-01..12-08; 12-10 does not spawn plans for them | evidenced | 12-10 PLAN requirements: `[DOC-07]` only. Phase directory has no 12-11 plan. |
| Locked D-01..D-06, D-09..D-13 stay as shipped; 12-10 implements remaining D-07/D-08/D-14/D-15/D-16 for the JSON-number-0 compare | evidenced | Decision coverage 16/16. Helper change is local to `_purchase_unsettled`. |

Supporting plan-level checks (not extra score rows):

| Item | Status | Evidence |
| --- | --- | --- |
| 12-10 JSON-number 0 % current table reaches OFFICIAL | closed | `test_doc07_driver_path_json_number_zero` passed. Independent helper probe: int `0` / float `0.0` settle. |
| 12-09 string-typed stale rule keeps DRAFT and blocks OFFICIAL | closed | `test_doc07_driver_path_stale_purchase_rule` passed. |
| 12-08 pending-only sentinel keeps DRAFT and blocks OFFICIAL | closed | `test_doc07_driver_path_pending_purchase_sentinel` passed. |
| Pending purchase row inside `rows` still blocks release | present | `test_doc07_release_pending_purchase_group` passed. |
| Planted-string settled path reaches OFFICIAL | present | `test_doc07_driver_path_release` passed. No longer the only settled-path evidence. |
| DRAFT markers inside workbook (oddHeader, banner, Chưa giải), not filename-only | present | `test_doc07_draft_markers` passed. |
| Missing side is JSON null / Excel None, never 0 | present | `test_rec01_missing_side_is_none` passed. `_cell(None)` returns None. |
| No skip/force on culvert CLI or MCP | present | `test_doc07_no_bypass` passed. Dossier `--draft` is a different subparser. |
| Whole-set `promote_set` all-or-nothing, by export_id, never mtime | present | `promote_set:1364` still default `require_token=True`. No `st_mtime` in culvert_output.py. Automated `verify.key-links` missed the same-file call; the call is in source. |
| Fail-closed missing hash field | present | `test_doc07_token_valid_missing_hash` in the suite. |
| Two-step: `culvert_reference` does not license release | present | `test_doc07_two_step` passed. |
| Unresolved quantity rows still build DRAFT | present | `test_doc07_official_gate` passed. |
| Culvert audit pack traces + domain discriminator; earthwork golden retained | present | `test_aud03_culvert_domain_skips_golden`, `test_aud03_culvert_accepted` passed. `tests/golden/` git diff empty. |
| CLI/MCP wrap the same ops | present | `kcs_cli/main.py` `--output-build` / `--output-release`. MCP `culvert_output_build` / `culvert_output_release`. `--rules` is a JSON string; `_takeoff_json` uses `json.loads` (numbers stay ints). MCP `culvert_rule_propose(rules: list[dict])` is the JSON-number path. |

### Deferred Items

None. Phase 13 EVAL-03 consumes OFFICIAL; it does not bind JSON number `0` to persisted `"0"`. The carried-forward gap is in-phase and is closed.

### Advisory (New Scope, Unevidenced)

None. WR-06 was the carried-forward SC5 gap and is closed. WR-01..WR-05 remain warnings from the prior report (not newly promoted, not in `gaps:`). 12-10's helper change did not introduce a new unevidenced blocker.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/culvert_reconcile.py` | ReconcileError, propose_rows, apply_adjustment, approve_group, compute_purchase, close_reference, verify_reference | VERIFIED | Substantive. `PURCHASE_DECISION_FIELDS` missing check treats `0` as present (`in (None, "")`). `compute_purchase` stringifies via `str(Decimal)`. Untouched by 12-10. |
| `src/kcs_core/culvert_output.py` | OutputError, builders, `_purchase_unsettled`, draft_blockers, official_blockers, promote_set | VERIFIED | `_agrees` is None-as-empty plus Decimal-equal. Both public predicates still pass `approved_rule`. `promote_set:1364` default token. File modified since prior verified (28cc872) — the gap-closure. |
| `src/kcs_core/ops.py` | op_culvert_reconcile_*, purchase_compute, rule_propose/approve, reference_*, output_build/export/release | VERIFIED | `_takeoff_json` is `json.loads` — numbers stay ints. Build op takes draft from `draft_blockers`. Untouched by 12-10. |
| `src/kcs_core/profile.py` | `token_valid` dict path fail-closed | VERIFIED | Unchanged. |
| `src/kcs_core/audit.py` | `_run_domain`, `_culvert_blockers`, culvert keys | VERIFIED | `_culvert_blockers` delegates to `official_blockers` (inherits the fixed helper). Untouched by 12-10. |
| `src/kcs_core/takeoff.py` | `approve_rule` hashes the stored table; `propose_rule` persists as given | VERIFIED | JSON numbers persist as given. Untouched by 12-10. |
| `src/kcs_cli/main.py` | `--output-build` / `--output-release` | VERIFIED | `--rules` is a JSON string. No skip flag. |
| `src/kcs_mcp/server.py` | typed tools wrapping one op each | VERIFIED | `culvert_rule_propose(..., rules: list[dict] \| None)` — JSON-RPC numbers stay ints. |
| `tests/test_culvert_output.py` | JSON-number-0 driver path + helper matrix + 12-07/12-08/12-09 bodies | VERIFIED | `test_doc07_driver_path_json_number_zero` and `test_doc07_purchase_field_compare_is_none_as_empty` present and green. Stale/sentinel/release bodies untouched and green. |

`gsd_run query verify.artifacts` on 12-10-PLAN: 2/2 passed (existence/pattern). Behavioral proof is the named tests, not this query.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| `culvert_output.py` | `culvert_reconcile.py` | `_purchase_unsettled` imports `PURCHASE_DECISION_FIELDS` and compares ok rows to the approved_rule payload | WIRED | Pattern found. Compare is None-as-empty plus Decimal-equal. |
| `ops.py` | `culvert_output.py` | build draft flag from `draft_blockers` | WIRED | ops.py:3600-3603. Unchanged; 12-10 did not retouch ops.py. |
| `culvert_output.py` | `culvert_output.py` | `promote_set` → `official_blockers(run_dir, export_id)` default token | WIRED | Line 1364. Automated `verify.key-links` reported false (same-file pattern miss); the call is present with the default. |
| `culvert_reconcile.py` | `takeoff.py` | copies `qty_native`; never calls `compute` | WIRED | Unchanged. |
| `kcs_mcp/server.py` | `ops.py` | each tool wraps one op | WIRED | MCP number path is now the settled JSON-0 input. |
| `kcs_cli/main.py` | `ops.py` | `--output-build` / `--output-release` | WIRED | `--rules` → `_takeoff_json` → `json.loads`. |
| `culvert_output.py` | `office.py` | `export_pdf` only | WIRED | |
| `ops.py` | `takeoff.py` | `op_culvert_rule_approve` → `approve_rule` → ledger only | WIRED | Persists JSON numbers as given. |
| `audit.py` | `culvert_output.py` | `_culvert_blockers` → `official_blockers` | WIRED | Pack agrees with the fixed helper. |
| `audit.py` | `golden_gate.py` | culvert path never calls `assert_official_writable` | WIRED | `tests/golden/` untouched. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| quantity workbook Đối chiếu | BVTC / takeoff / difference | `run/culvert/reconcile/rows.json` (copied) | yes | FLOWING |
| quantity workbook | missing side | `_cell(None)` → openpyxl None | null, not 0 | FLOWING |
| purchase workbook Vật tư | purchase_qty / waste / stock | `purchase.json["rows"]` copied verbatim | yes | FLOWING |
| purchase workbook Chưa giải | pending sentinel | `purchase.json["pending"]` | yes | FLOWING |
| DRAFT marker | oddHeader + banner | written when op `draft=True` | applied when blockers nonempty | FLOWING |
| OFFICIAL accepted set | six files under `run/culvert/output/<export_id>/` | `promote_set` after op-written token | yes on JSON-number 0 path and planted-string path | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| JSON-number 0 % driver path + helper matrix + 12-07/12-08/12-09 DOC-07 bodies + SC1-4 regression | `pytest` 21 named tests listed in Step 7b | 21 passed | PASS |
| Independent helper compare matrix | `uv run python -c` importing `_purchase_unsettled` | int `0` / `0.0` / `"0"` settle; `None` / `""` / `"10"` / `False` stale | PASS |
| `tests/golden/` regression | `git diff --stat -- tests/golden/` | empty | PASS |
| Forbidden-file regression | `git diff --stat -- src/kcs_core/ops.py src/kcs_core/audit.py src/kcs_cli src/kcs_mcp src/kcs_core/culvert_reconcile.py src/kcs_core/takeoff.py` | empty | PASS |

Named tests run this pass (all passed): `test_doc07_driver_path_json_number_zero`, `test_doc07_purchase_field_compare_is_none_as_empty`, `test_doc07_driver_path_stale_purchase_rule`, `test_doc07_driver_path_pending_purchase_sentinel`, `test_doc07_driver_path_release`, `test_doc07_release_pending_purchase_group`, `test_doc07_official_gate`, `test_doc07_no_bypass`, `test_doc07_two_step`, `test_doc07_draft_markers`, `test_doc07_promote_whole_set`, `test_rec01_two_sides_difference_status`, `test_rec01_pair_proposal`, `test_rec01_missing_side_is_none`, `test_rec02_adjustment_isolated`, `test_rec03_not_filename_authority`, `test_doc04_quantity_workbook`, `test_doc04_purchase_workbook`, `test_doc06_no_xlsm_save`, `test_aud03_culvert_domain_skips_golden`, `test_aud03_culvert_accepted`.

### Probe Execution

| Probe | Command | Result | Status |
| ----- | ------- | ------ | ------ |
| — | no `scripts/*/tests/probe-*.sh` declared for this phase | skipped | SKIP |

No phase-declared probe scripts. The JSON-number 0 named test plus the independent helper probe are the Step 7b evidence for SC5.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| REC-01 | 12-01, 12-02 | Two-sided identity reconcile | SATISFIED | named rec01 tests, regression this pass |
| REC-02 | 12-02 | Isolated adjustment + group approve + unresolved visible | SATISFIED | named rec02 tests. WR-04 unclean-crash remains a robustness warning. |
| REC-03 | 12-04 | Versioned reference set | SATISFIED | named rec03 tests; close does not write `culvert_release` |
| DOC-04 | 12-05 | Quantity+reconcile XLSX | SATISFIED | test_doc04_quantity_workbook |
| DOC-05 | 12-03, 12-05 | Purchase table from approved basis | SATISFIED | RULE_KINDS + compute_purchase + purchase workbook. Survey never invents defaults. A grounded 0 % computes and now settles. |
| DOC-06 | 12-01, 12-05 | PDF via Excel COM, print areas, content check | SATISFIED | export path unchanged by 12-10; test_doc06_no_xlsm_save passed |
| DOC-07 | 12-01, 12-05, 12-06, 12-07, 12-08, 12-09, 12-10 | DRAFT in-document; OFFICIAL gate; no bypass | SATISFIED | JSON-number 0 current table leaves DRAFT and promotes. String CR-02 still keeps DRAFT. No skip flags. REQUIREMENTS.md already ticks DOC-07 Complete — that checkbox is not this pass's evidence. 12-10-SUMMARY claiming DOC-07 complete is not this pass's evidence. |
| AUD-03 | 12-01, 12-06 | Culvert audit pack, no K95/K98 demand, shared safety kept | SATISFIED | domain discriminator + quantities.culvert + outputs.culvert_export + earthwork golden retained |

No orphaned Phase 12 requirement IDs. Plans claim REC-01, REC-02, REC-03, DOC-04, DOC-05, DOC-06, DOC-07, AUD-03. REQUIREMENTS.md tracker still shows REC-01..AUD-03 as Gaps Found except DOC-07 Complete — tracker state, not verification evidence.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
| ----------- | ----------- | -------- | --------- | ---------- | ----------------- | --------- |
| tests/test_culvert_reconcile.py | REC-01, REC-02, REC-03 | yes | 0 | no | value / behavioral | OK for rec01-03 |
| tests/test_culvert_output.py | DOC-04..07 | yes | 0 (`requires_excel` skip is host-probe helper only, line 39) | no | value / behavioral | JSON-number 0 driver path and helper matrix present and green. String CR-02, pending sentinel, planted-string release remain. |
| tests/test_audit.py | AUD-03 | yes | 0 | no | value | OK |
| tests/test_kcs_mcp.py | CLI/MCP parity | yes | 0 | no | membership | tools wrap the same ops |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 0 (the prior hole — no body proposes `waste_pct` as JSON number 0 — is closed)

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/kcs_core/culvert_output.py | 784-810 | PDF written immediately; existing path refused | Warning | Failed content check bricks `--output-export` (WR-01). Unchanged by 12-10. Not in prior `gaps:`. |
| src/kcs_core/culvert_output.py | 867-871 | DRAFT detected from oddHeader only | Warning | Banner-only workbook classified non-draft (WR-02). Unchanged by 12-10. |
| src/kcs_core/ops.py | 1400-1446 | `op_pending` ignores reference/release | Warning | "nothing pending" while D-15 still blocks (WR-03). File not modified since prior verified. |
| src/kcs_core/ops.py | 3359-3362 | no `DecimalException` on propose | Warning | Unclean BVTC crashes propose (WR-04). File not modified since prior verified. |
| src/kcs_core/culvert_output.py | 1121 | `rows + pending` concatenation | Warning | Duplicate pending reasons on real `compute_purchase` demand rows (WR-05). File-level status loop unchanged by 12-10. |
| src/kcs_core/culvert_output.py | 721-722 | writer default `draft = bool(pending)` | Info | IN-03. Not reachable through the build op. |
| src/kcs_core/culvert_output.py | 1370-1377 | dead `or` fallback after official_blockers already required the token | Info | IN-04. Unchanged. |

No `TBD` / `FIXME` / `XXX` in the phase-modified core files. Remaining `or ""` inside `_purchase_unsettled` is for `status` / `rule_id` / `material` lookups, not `PURCHASE_DECISION_FIELDS`.

The prior blocker (`str(row.get(field) or "") == str(rule.get(field) or "")` at 1143-1145) is gone. Replaced by `_agrees` at 1144-1157.

### Code Review Findings (12-REVIEW.md)

Independently verified against source + tests this pass. Not trusted from the review text.

| ID | Review claim | Verifier result |
| --- | --- | --- |
| Prior CR-01 (deadlock) | CLI/MCP cannot promote OFFICIAL | CLOSED (12-07). Driver-path tests green. |
| Prior CR-02 (hashless token) | Release op writes no `summary_hash` | CLOSED (12-07). |
| 12-08 CR-01 (pending-blind predicates) | `draft_blockers` / `official_blockers` ignore `pending` and file `status` | CLOSED. Helper + named tests. |
| 12-09 CR-02 (stale purchase vs current rule, string fields) | `_purchase_unsettled` settles from the artefact alone | CLOSED for string-typed fields. Named test green this pass. |
| **12-REVIEW WR-06 (`or ""` treats numeric 0 as missing)** | Grounded 0 % never string-equals persisted `"0"`; recompute cannot clear | **CLOSED.** Helper is None-as-empty plus Decimal-equal. Named driver-path test green. Independent probe green. |
| WR-01 (PDF not all-or-nothing) | prior WR-02 | CONFIRMED in source (`export_workbooks_pdf` writes each PDF immediately). Warning. Unchanged by 12-10. |
| WR-02 (`content_check` oddHeader-only) | prior WR-05 | CONFIRMED (`culvert_output.py:867-871`). Warning. Unchanged by 12-10. |
| WR-03 (`op_pending` ok while D-15 blocks) | prior WR-06 | CONFIRMED (`ops.py` lists reconcile groups). Warning. Out of 12-10 file list. |
| WR-04 (unclean BVTC → `InvalidOperation`) | prior WR-04 | CONFIRMED in source. Warning. Out of 12-10 file list. |
| WR-05 (pending reasons duplicated) | concatenation at `:1131` | CONFIRMED. Warning — fail-closed, inflated count. Field loop still walks `ok` rows only. |
| IN-02 | neither driver-path test isolates `official_blockers` | The JSON-0 body now promotes (`status ok`, accepted `export.json`), so the official half of the settled path is exercised. Stale-rule body's release assert can still be satisfied by the DRAFT-set short-circuit; that is the 12-09 keep-DRAFT contract, not a remaining hole. |
| IN-03 | writer default remains `draft = bool(pending)` | CONFIRMED (`:721-722`). Not reachable through the build op. Info. |
| IN-04 | dead `or` fallback in `promote_set` audit message | CONFIRMED in source (`:1370-1377`). Info. |
| IN-05 | missing `rule_id` unpinned; material/unit not in compare | CONFIRMED. Adding `material`/`unit` is a product decision, not this gap. |

### Decision Coverage

All 16 CONTEXT.md decisions (D-01..D-16) are substring-honored in shipped artifacts (`gsd_run query check.decision-coverage-verify` → honored 16/16, blocking false). D-07 (do not default missing waste to 0 %) is honored at compute time (`in (None, "")`) and at the DRAFT predicate (explicit 0 % is a current decision, not a different table). D-08 current-decision binding holds for JSON number `0` and still flags string `"10"` vs `"0"`.

### Unverified prohibitions — human review recommended

19 judgment-tier must-NOT items. Autonomous LLM-judge found each honored in source/tests this pass. They stay flagged because the verification method is judgment, not test-tier enforcement. Not a silent pass of the prohibition block; not a hard halt.

### Human Verification Required

None. No `<human-check>` blocks in 12-01..12-10 PLAN files. No behavior-unverified truths. The OFFICIAL miss from the prior report is now programmatic and green. Visual DRAFT markers are pinned by `test_doc07_draft_markers`.

### Gaps Summary

None remaining. 12-10 delivered the None-as-empty compare 12-VERIFICATION.md asked for. A currently-approved purchase table whose `waste_pct` is JSON number `0` leaves DRAFT and promotes OFFICIAL on the shared op path. String-typed CR-02 still keeps DRAFT. 12-08 pending/status still pauses. Goldens, ops, audit, CLI, MCP, reconcile, and takeoff are untouched.

WR-01..WR-05 and IN-03..IN-05 remain warnings/info from 12-REVIEW, out of this gap-closure contract.

---

_Verified: 2026-09-19T03:12:00Z_
_Verifier: Claude (gsd-verifier)_
