---
phase: 12-reconciliation-and-controlled-outputs
verified: 2026-09-17T12:16:42Z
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
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-CONTEXT.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-RESEARCH.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-REVIEW.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-PATTERNS.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/12-VALIDATION.md
  - .planning/phases/12-reconciliation-and-controlled-outputs/COVERAGE.md
  - src/kcs_core/culvert_reconcile.py
  - src/kcs_core/culvert_output.py
  - src/kcs_core/ops.py
  - src/kcs_core/audit.py
  - src/kcs_core/takeoff.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_reconcile.py
  - tests/test_culvert_output.py
  - tests/test_audit.py
  - tests/test_kcs_mcp.py
  - tests/test_culvert_takeoff.py
covered_digest: "v1:sha256:65b49e9550b34b58b3c89dab8c4d6e74ae5983755908375b295b4843c7cff15d"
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
gaps:
  - truth: "Engineer sees DRAFT with watermark and unresolved list inside the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0, unresolved rows are not dropped, and CLI/MCP has no path that bypasses this gate; the culvert audit pack traces every number without demanding K95/K98 fixtures"
    status: failed
    reason: "The DRAFT half, the no-bypass flags, missing-as-null, and the culvert-domain audit pack are present. The OFFICIAL half is unreachable through the shared ops that CLI and MCP actually call (12-REVIEW CR-01 and CR-02, independently reproduced). op_culvert_output_build always marks the first set DRAFT because _culvert_blockers includes 'no culvert_release' until a release has already succeeded. official_blockers then refuses any set whose manifest says draft:true AND, when every other D-14 condition is clear, still demands a current culvert_release token — the token op_culvert_output_release is supposed to write. The op pauses and writes no ledger row. Independently, the dict the op would write omits summary_hash; token_valid does token['summary_hash'] and KeyError is not in the op's except lists. Green tests reach promote_set only by calling build_*_workbook(..., draft=False) and planting a pre-hashed ledger row."
    artifacts:
      - path: src/kcs_core/ops.py
        issue: "op_culvert_output_build sets draft = bool(_culvert_blockers(run_dir)), which is nonempty until a release already exists. op_culvert_output_release concatenates official_blockers (requires the token) before write_approvals, then write_approvals({approved, export_id, **official_provenance(...)}) with no summary_hash."
      - path: src/kcs_core/audit.py
        issue: "_culvert_blockers always appends 'no culvert_release decision covers a whole staged set' when released_export_id is None, then returns. That reason is an audit accepted-condition, not a workbook-DRAFT reason."
      - path: src/kcs_core/culvert_output.py
        issue: "official_blockers refuses manifest['draft'] and, when otherwise empty, appends the missing-token reason via release_token_current → token_valid."
      - path: src/kcs_core/profile.py
        issue: "token_valid on a dict uses token['summary_hash'] (KeyError). official_provenance never emits summary_hash. Every other official gate sets it explicitly before/beside official_provenance."
      - path: tests/test_culvert_output.py
        issue: "_staging_set builds with draft=False and record_export(draft=False), bypassing the op. _token() always inserts summary_hash. test_doc07_release_two_step_token plants that row, then calls the op; classify_decisions is given only the plant."
    missing:
      - "Do not use the audit-pack accepted list as the workbook DRAFT predicate. Draft = unresolved quantities/reference/purchase, never 'this run has not been released yet'."
      - "op_culvert_output_release pre-check must not require the token it is about to write (official_blockers(..., require_token=False) or filter that reason). promote_set still requires the token after write_approvals."
      - "write_approvals for culvert_release must set summary_hash(release_payload(export_id, manifest)) on the row."
      - "token_valid must fail closed with token.get('summary_hash'), never KeyError."
      - "Add one driver-path test: closed reference + approved purchase + settled purchase.json + op_culvert_output_build + (host-faked or synthetic) export + op_culvert_output_release with no planted culvert_release row. Assert status==ok, accepted export.json exists, and the op-written ledger row token_valids against release_payload. Until the gate is fixed this test must fail."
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
    reason: "test_aud03_culvert_domain_skips_golden; earthwork branch still appends the golden row. tests/golden/ git diff empty. Judgment-tier."
  - statement: "MUST NOT implement DRAFT as a filename stem only"
    verification: judgment
    flagged: true
    reason: "test_doc07_draft_markers (oddHeader + Chưa giải + đề xuất/đã duyệt). Judgment-tier."
  - statement: "MUST NOT overwrite a source or an existing output path; MUST NOT save a .xlsm"
    verification: judgment
    flagged: true
    reason: "test_doc06_no_xlsm_save; suffix and existing-path refusals in culvert_output. Judgment-tier."
  - statement: "MUST NOT add a skip-gate parser option on CLI or MCP"
    verification: judgment
    flagged: true
    reason: "test_doc07_no_bypass; confirm=False pauses, it does not skip. Judgment-tier. No-bypass holds; the gate is also unpassable."
  - statement: "MUST NOT treat a closed reference token as a release license"
    verification: judgment
    flagged: true
    reason: "reference_blockers and release_token_current are different gates. Over-enforced into deadlock (see gaps). Judgment-tier."
  - statement: "MUST NOT select staging by newest-file mtime"
    verification: judgment
    flagged: true
    reason: "culvert_output has no st_mtime; selection is by export_id. Judgment-tier."
  - statement: "MUST NOT default missing waste to 0 percent, missing stock to a length, or missing round to ROUND_UP"
    verification: judgment
    flagged: true
    reason: "test_doc05_purchase_survey_never_invents_a_default; missing fields stay pending. Judgment-tier."
---

# Phase 12: Reconciliation and Controlled Outputs Verification Report

**Phase Goal:** Kỹ sư nhận bảng đối chiếu trung thực giữa BVTC và bóc tách theo từng dòng, xuất bảng khối lượng, đối chiếu và vật tư/đặt hàng ra Excel/PDF có nguồn, công thức và quyết định duyệt, với cổng DRAFT/OFFICIAL chặn bản chính thức khi còn vấn đề chưa giải, và audit pack cho phép truy từng số về nguồn.

**Verified:** 2026-09-17T12:16:42Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

The numeric core of Phase 12 is in the tree: identity-keyed pairing, missing sides as JSON null, isolated adjustment, purchase as a fourth rule kind, two new workbooks, in-workbook DRAFT markers, PDF via `office.export_pdf` (SaveAs FileFormat 57), whole-set `promote_set`, and a culvert-domain audit pack that does not demand K95/K98 fixtures. CLI and MCP both call the same `op_*`. There is no `--force` / skip-gate on the culvert drivers.

That is not the phase goal. The goal's headline capability is an engineer-reachable DRAFT/OFFICIAL gate. **12-REVIEW CR-01 and CR-02 are confirmed against the source and against a live driver-path probe.** A 516-green suite is not evidence: the suite never takes `op_culvert_output_build` → export → `op_culvert_output_release` without planting a hashed `culvert_release` row and building the workbooks with `draft=False`.

### Independent check of 12-REVIEW CR-01 / CR-02

**CR-01 — CONFIRMED (deadlock).** On a `_releasable_run(..., release_token=False)` (closed reference, approved purchase rules, settled `purchase.json`, four-file staged set already built non-draft by the test helper):

- `_culvert_blockers` = `["culvert: no culvert_release decision covers a whole staged set: a closed reference set is step 1 only (D-15 step 2)"]`
- `op_culvert_output_build` → `status=paused`, `draft=True`, artifacts `quantity-DRAFT.xlsx` / `purchase-DRAFT.xlsx`
- `op_culvert_output_release(run, "export-A", "Tran Thi Lan")` on the *pre-staged non-draft* set → `status=paused`, blocker "no approved-and-current culvert_release decision over these exact file hashes", **no** `culvert_release` ledger row, accepted dir does not exist

There is no `--approve-release` and no skip/force flag. Repeat forever.

**Flip side, also confirmed:** after a planted hashed token lets the op return `ok`, a *new* `op_culvert_output_build` returns `status=ok`, `draft=False`, artifacts `quantity.xlsx` / `purchase.xlsx` for a set that has not itself been released. The DRAFT predicate is "has any release ever happened", not "is this set unsettled".

**CR-02 — CONFIRMED (hashless token / KeyError).** The dict `op_culvert_output_release` passes to `write_approvals` is `{approved, export_id, **official_provenance(...)}`. `official_provenance` never emits `summary_hash`. Direct construction of that dict:

- keys: `action, approved, canonical_payload, core_version, driver, export_id, gate, human_evidence, reviewer, summary_text, timestamp`
- `token_valid(op_token, payload)` → `KeyError('summary_hash')`
- `release_token_current` after writing that row → `KeyError`
- `official_blockers` after writing that row → `KeyError`

KeyError is not in the op's `except` lists (`OutputError` / `ReconcileError` / `OSError` / `ValueError` / `TypeError`).

On the planted-token path the green test uses: `CULVERT_RELEASE_COUNT 1 -> 2`. Row 0 has `summary_hash`; row 1 (op-written) does not. `classify_decisions` on the full ledger marks the plant **superseded** and the op-written row **stale**. The audit `effective` map would not name the decision that licensed OFFICIAL. `test_doc07_release_two_step_token` never classifies the op-written row; it passes `[decision]` (the plant only).

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Engineer reconciles BVTC against takeoff by component/material/unit/scope and sees both sides, the difference, and each row's status — not just a final total, and no auto-picking the closest number (REC-01, D-01) | VERIFIED | `propose_rows` keys `_identity(material, component, unit, scope_ids)`. `test_rec01_two_sides_difference_status` (difference `10-12=-2`, status mismatch). `test_rec01_pair_proposal` keeps close numbers of unlike identity as two rows. `test_rec02_group_form` is match_level group with named members, no back-allocation. |
| 2 | Engineer records a decision and justification for each conflict; adjustment is separated from measured geometry; unresolved stay visible; no fudge-to-match (REC-02, D-03, D-04) | VERIFIED | `apply_adjustment` rewrites only `rows.json`; `test_rec02_adjustment_isolated` asserts `results.json` bytes unchanged and `after_adjustment` in its own column. `test_rec02_exclusion_unmatched` surfaces unmatched exclusions. `test_rec02_group_approve` writes a content-hashed `culvert_reconcile` token. Difference is pre-adjustment. |
| 3 | Engineer closes the versioned culvert reference set after approving source/scope/rules/decisions, with expected traceable to row/cell/page; golden tests use that set; `_Chuan.xlsx`, purchase numbers, or unresolved conflicts are never authority (REC-03, D-13, D-15 step 1) | VERIFIED | `close_reference` stays `preparing` until blockers empty; token is `gate=culvert_reference` with `summary_hash` (unlike the release op). `test_rec03_reference_preparing`, `test_rec03_not_filename_authority`, `test_rec03_reference_verify_synthetic`, `test_rec03_reference_conflict_cannot_close`. |
| 4 | Engineer exports a NEW XLSX quantity+reconcile workbook and a separate purchase workbook, then PDF via Excel COM preserving print areas; sources and accepted outputs are not overwritten; purchase numbers do not replace design/takeoff (DOC-04, DOC-05, DOC-06, D-09..D-12) | VERIFIED | `test_doc04_quantity_workbook` (Tổng hợp / Đối chiếu / Chi tiết / Phụ lục / Chưa giải, A3 landscape paperSize 8, xlsm refused). `test_doc04_purchase_workbook`, `test_doc05_purchase_pending_missing_field`, `test_doc05_purchase_survey_never_invents_a_default`. `test_doc06_no_xlsm_save`. `test_doc06_export_pdf_and_content_check` and `test_host_probe_oddheader_a3_print_area` passed on this host (`EXCEL_OK`). No `ExportAsFixedFormat` in `culvert_output.py`. Purchase sheet copies `purchase.json`; quantity sheet copies `rows.json`. |
| 5 | Engineer sees DRAFT watermark and unresolved list INSIDE the workbook/PDF while problems remain, and OFFICIAL is released only when the whole mandatory scope has data, current decisions and passing checks; missing numbers do not become 0; unresolved rows are not dropped; CLI/MCP has no path that bypasses this gate; culvert audit pack traces every number without demanding K95/K98 fixtures but keeps shared safety checks (DOC-07, AUD-03, D-14, D-15, D-16) | FAILED | DRAFT-in-document, missing-as-null, no skip flags, and the culvert audit pack **are** present (see supporting rows below). OFFICIAL through CLI/MCP is a deadlock (CR-01) and the token the op writes cannot `token_valid` (CR-02). Independently reproduced; see probe table. Phase 13 EVAL-03 consumes OFFICIAL — it does not fix this gate. Do not defer. |

**Score:** 4/5 truths verified (0 present, behavior-unverified)

Supporting plan-level checks (not extra score rows; they do not salvage SC5):

| Item | Status | Evidence |
| --- | --- | --- |
| DRAFT markers inside workbook (oddHeader, banner, Chưa giải, đề xuất/đã duyệt), not filename-only | present | `test_doc07_draft_markers`; `_sheet` writes banner + `oddHeader.center.text = "DRAFT"` |
| Missing side is JSON null / Excel None, never 0 | present | `test_rec01_missing_side_is_none`; `_cell(None)` returns None; incomplete Tổng hợp total is None + pointer to Chưa giải |
| No skip/force on culvert CLI or MCP | present | `test_doc07_no_bypass`; dossier `--draft` is a different subparser and forces DRAFT, not OFFICIAL |
| Whole-set `promote_set` all-or-nothing, by export_id, never mtime | present at function level | `test_doc07_promote_whole_set`, `test_doc07_promote_all_or_nothing`, `test_doc07_promote_by_export_id`. Unreachable through the op without a planted token. |
| Culvert audit pack traces + domain discriminator; earthwork golden retained | present | `test_aud03_culvert_accepted`, `test_aud03_culvert_trace`, `test_aud03_culvert_payload`, `test_aud03_culvert_domain_skips_golden`. Accepted kind in those tests is reached via planted token + direct `promote_set`. `tests/golden/` git diff empty. |
| Two-step: `culvert_reference` does not license release | over-enforced | Step 1 does not satisfy `release_token_current`. Step 2 cannot be written by the op (CR-01) and would KeyError (CR-02). |
| CLI/MCP wrap the same ops | present | `kcs_cli/main.py:489-497`, `kcs_mcp/server.py:880-888` and `995-1008`. That is why both drivers are deadlocked together. |

### Code Review Findings (12-REVIEW.md)

Independently verified against source + a live probe. Not trusted from the review text.

| ID | Review claim | Verifier result |
| --- | --- | --- |
| CR-01 | CLI/MCP cannot promote OFFICIAL — draft predicate and token pre-check deadlock | CONFIRMED. Blocker. |
| CR-02 | Release op writes `culvert_release` with no `summary_hash`; `token_valid` KeyErrors | CONFIRMED. Blocker. Latent on the paused path; live on the planted-token path (hashless row appended; classify lies). |
| WR-01 | Green tests never take the driver path to OFFICIAL | CONFIRMED. `_staging_set(..., draft=False)` + `_token()` + plant. |
| WR-02 | PDF export is not all-or-nothing | CONFIRMED in source (`export_workbooks_pdf` writes each PDF immediately, refuses existing). Warning, not the SC5 miss. |
| WR-03 | `purchase_base` pending message inverted | CONFIRMED in source (`culvert_reconcile.py` ~711-722). Warning. |
| WR-04 | Unclean BVTC values crash `propose_rows` | CONFIRMED in source: difference is computed before unresolved is used as a guard; `_dec("#VALUE!")` is `InvalidOperation`. Warning for REC-02 robustness. |
| WR-05 | `content_check` treats DRAFT as oddHeader-only | CONFIRMED (`culvert_output.py:869-871`). Warning vs D-16 belt-and-suspenders. |
| WR-06 | `op_pending` goes `ok` while D-15 steps still block OFFICIAL | CONFIRMED (`ops.py:1400-1446` lists reconcile groups only). Warning. |
| IN-01..IN-03 | rounding getattr, MCP docstring, `approve_group` silent extra ids | Noted, non-blocking. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/kcs_core/culvert_reconcile.py` | ReconcileError, propose_rows, apply_adjustment, approve_group, compute_purchase, close_reference, verify_reference | VERIFIED | Substantive; copies `qty_native`; no `takeoff.compute`. |
| `src/kcs_core/culvert_output.py` | OutputError, build_quantity_workbook, build_purchase_workbook, export_workbooks_pdf, content_check, official_blockers, promote_set | VERIFIED (files) / HOLLOW on driver release | Builders and `promote_set` are real. `official_blockers` + op wiring cannot complete OFFICIAL. |
| `src/kcs_core/ops.py` | op_culvert_reconcile_*, purchase_compute, reference_*, output_build/export/release | VERIFIED (exists, wired) | Release op is the gate and the deadlock. |
| `src/kcs_core/audit.py` | `_run_domain`, `_culvert_blockers`, `culvert:reconcile:`, `culvert:reference`, `culvert:release:{export_id}`, `quantities.culvert`, `outputs.culvert_export` | VERIFIED | Keys registered before `areas:confirm`. `_culvert_blockers` is the wrong DRAFT predicate. |
| `src/kcs_core/takeoff.py` | `RULE_KINDS` includes `purchase`; `discover_purchase` | VERIFIED | Tuple `("kgm", "conversion", "rounding", "purchase")`; `--kind` matches. |
| `src/kcs_cli/main.py` | `--reconcile-*` `--purchase-compute` `--reference-*` `--output-*` | VERIFIED | Dispatches to the same ops. No skip flag. |
| `src/kcs_mcp/server.py` | typed tools wrapping one op each | VERIFIED | `culvert_output_release` does not expose `confirm`; default True. |
| `tests/test_culvert_reconcile.py` | rec01/rec02/rec03 named tests | VERIFIED | Named tests run this pass: 8 passed. |
| `tests/test_culvert_output.py` | host probe, doc04-07 | VERIFIED as files; WR-01 on OFFICIAL path | 17+8 named tests run this pass including Excel PDF. |
| `tests/test_audit.py` | aud03 culvert accepted/trace/payload | VERIFIED | Reaches `kind=accepted` only via planted token + `promote_set`. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `culvert_reconcile.py` | `takeoff.py` | copies `qty_native` from `results.json`; never calls `compute` | WIRED | `_takeoff_lines` reads persisted lines. |
| `audit.py` | `ops.py` | `_decision_key` `culvert_reconcile` / `culvert_reference` / `culvert_release` before `areas:confirm`; `_run_domain` on payload | WIRED | Domain recorded. |
| `kcs_mcp/server.py` | `ops.py` | each tool wraps one op | WIRED | Same deadlock as CLI. |
| `kcs_cli/main.py` | `ops.py` | `--output-build` / `--output-release` | WIRED | `main.py:489-497`. |
| `culvert_output.py` | `office.py` | `export_pdf` only | WIRED | No `ExportAsFixedFormat`. |
| `culvert_output.py` | `culvert_reconcile.py` | quantity copies `rows.json`; purchase copies `purchase.json` | WIRED | Missing purchase.json keeps set DRAFT (named). |
| `ops.py` | `culvert_output.py` | `op_culvert_output_release` runs `official_blockers` then hashes staged files then `promote_set` | NOT_WIRED | Runs `official_blockers` (which requires the token) **before** write; then writes a **hashless** row; then `promote_set`. "Hashes staged files" is false for the row the op writes. Paused writes nothing accepted (that half is true). |
| `audit.py` | `golden_gate.py` | earthwork/both still append golden rows; culvert path never calls `assert_official_writable` | WIRED | No `assert_official_writable` on the culvert path. `verify_golden` remains the earthwork op. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| quantity workbook Đối chiếu | BVTC / takeoff / difference | `run/culvert/reconcile/rows.json` (copied, not recomputed) | yes | FLOWING |
| quantity workbook | missing side | `_cell(None)` → openpyxl None | null, not 0 | FLOWING |
| purchase workbook | purchase_qty / waste / stock / remainder | `run/culvert/reconcile/purchase.json` from `compute_purchase` | yes, or pending naming the field | FLOWING |
| takeoff side of a reconcile row | `qty_native` | `takeoff/results.json` | byte-for-byte copy | FLOWING |
| DRAFT marker | oddHeader + banner row | written at build time when `draft=True` | yes | FLOWING |
| OFFICIAL accepted set | six files under `run/culvert/output/<export_id>/` | `promote_set` after a current `culvert_release` token | driver path never reaches it | DISCONNECTED from CLI/MCP |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| REC-01/02/03 named tests | `pytest tests/test_culvert_reconcile.py::test_rec01_* ::test_rec02_group_form ::test_rec02_adjustment_isolated ::test_rec02_exclusion_unmatched ::test_rec03_reference_preparing ::test_rec03_not_filename_authority` | 8 passed | PASS |
| DOC-04/05/06/07 draft + aud03 | `pytest … test_doc04_quantity_workbook test_doc05_* test_doc06_no_xlsm_save test_doc07_draft_markers test_doc07_official_gate test_doc07_release_two_step_token test_aud03_*` | 9 passed | PASS (OFFICIAL tests plant a token) |
| Promote / PDF / no-bypass | `pytest … test_doc07_promote_whole_set test_doc07_promote_all_or_nothing test_doc07_no_bypass test_doc06_export_pdf_and_content_check test_host_probe_oddheader_a3_print_area test_rec02_group_approve test_doc05_purchase_survey_never_invents_a_default test_doc05_purchase_rule_gate` | 8 passed (Excel COM used) | PASS |
| Driver-path OFFICIAL (no planted token) | `op_culvert_output_build` then `op_culvert_output_release` on `_releasable_run(release_token=False)` | build always DRAFT; release paused on missing token; ledger unchanged | FAIL |
| Op-written token | construct the write_approvals dict the op uses; `token_valid` | `KeyError('summary_hash')` | FAIL |
| Planted then op | `op_culvert_output_release` after `_token()` | status ok; 1→2 culvert_release rows; last row hashless; classify superseded+stale; subsequent build is non-DRAFT | FAIL vs D-15/D-16 |
| `tests/golden/` regression | `git diff --stat -- tests/golden/` | empty | PASS |

### Probe Execution

| Probe | Command | Result | Status |
| --- | --- | --- | --- |
| — | no `scripts/*/tests/probe-*.sh` declared for this phase | skipped | SKIP |

No phase-declared probe scripts. The driver-path Python probe above is the Step 7b evidence for SC5.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| REC-01 | 12-01, 12-02 | Two-sided identity reconcile | SATISFIED | named rec01/rec02_group_form tests |
| REC-02 | 12-02 | Isolated adjustment + group approve + unresolved visible | SATISFIED | named rec02 tests. WR-04 unclean-crash is a robustness warning, not a missing column. |
| REC-03 | 12-04 | Versioned reference set | SATISFIED | named rec03 tests; close does not write `culvert_release` |
| DOC-04 | 12-05 | Quantity+reconcile XLSX | SATISFIED | test_doc04_quantity_workbook |
| DOC-05 | 12-03, 12-05 | Purchase table from approved basis | SATISFIED | RULE_KINDS + compute_purchase + purchase workbook |
| DOC-06 | 12-01, 12-05 | PDF via Excel COM, print areas, content check | SATISFIED | host probe + test_doc06_export_pdf_and_content_check on this host |
| DOC-07 | 12-01, 12-05, 12-06 | DRAFT in-document; OFFICIAL gate; no bypass | BLOCKED | DRAFT and no-bypass hold. OFFICIAL is unreachable through CLI/MCP (CR-01/CR-02). |
| AUD-03 | 12-01, 12-06 | Culvert audit pack, no K95/K98 demand, shared safety kept | SATISFIED | domain discriminator + quantities.culvert + outputs.culvert_export + earthwork golden retained. `kind=accepted` in tests uses the planted path; a real driver release never gets there (DOC-07). |

No orphaned Phase 12 requirement IDs. REQUIREMENTS.md already ticks these Complete — that checkbox is not evidence.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| tests/test_culvert_reconcile.py | REC-01, REC-02, REC-03 | yes | 0 | no | value / behavioral | OK for rec01-03; `test_rec02_group_approve` asserts `effective` only — docstring claims stale-after-edit |
| tests/test_culvert_output.py | DOC-04..07 | yes | 0 | no | value / behavioral | WR-01: OFFICIAL tests bypass the op (`draft=False` + planted `summary_hash`). `test_doc07_no_bypass` only asserts flag names. |
| tests/test_audit.py | AUD-03 | yes | 0 | no | value | `test_aud03_culvert_accepted` calls `promote_set` on `_releasable_run` (planted token) |
| tests/test_kcs_mcp.py | CLI/MCP parity | yes | 0 | no | membership | INTEGRATE_TOOLS includes the new ops |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 2 (group-approve stale-date; driver-path OFFICIAL) → WARNING. The OFFICIAL miss is already a FAILED truth with a red probe, not merely a weak test.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| src/kcs_core/ops.py | 3600-3609 | DRAFT predicate reuses `_culvert_blockers` (includes unreleased) | Blocker | First build always DRAFT; after any release, later builds can be non-DRAFT |
| src/kcs_core/ops.py | 3751-3801 | Requires token then writes hashless token | Blocker | Release cannot complete; or completes then KeyError / lying classify |
| src/kcs_core/profile.py | 153 | `token["summary_hash"]` | Blocker | Fail-open crash vs fail-closed refuse |
| src/kcs_core/culvert_output.py | 784-810 | PDF written immediately; existing path refused | Warning | Failed content check bricks `--output-export` (WR-02) |
| src/kcs_core/culvert_reconcile.py | 337-339, 424-426 | difference before unresolved / `_dec` on dirty BVTC | Warning | Unclean cached value crashes propose (WR-04) |
| src/kcs_core/culvert_output.py | 869-871 | DRAFT detected from oddHeader only | Warning | Banner-only workbook classified non-draft (WR-05) |
| src/kcs_core/ops.py | 1400-1446 | `op_pending` ignores reference/release | Warning | "nothing pending" while OFFICIAL is blocked (WR-06) |
| tests/test_culvert_output.py | 247-276, 202-207, 884-917 | Fixture bypass of the op | Warning | Suite green while the engineer path is dead |

No `TBD` / `FIXME` / `XXX` in the phase-modified core files.

### Decision Coverage

All 16 CONTEXT.md decisions (D-01..D-16) are substring-honored in shipped artifacts (`gsd_run query check.decision-coverage-verify` → honored 16/16, blocking false). That gate does not prove D-15's *runtime* two-step: the two named gates exist, but step 2 cannot be completed through the drivers. That miss is the FAILED truth above, not a decision-coverage warning.

### Human Verification Required

None that change status. DRAFT-in-PDF text was observed by the named Excel tests on this host. The OFFICIAL miss is programmatic, not a UAT item.

### Gaps Summary

Phase 12 delivered the reconcile/purchase/reference/workbook/PDF/audit *pieces*. It did not deliver an engineer-reachable OFFICIAL release.

Root cause is one predicate used in two places it does not belong:

1. Workbook DRAFT is tied to `_culvert_blockers`, which includes "no release yet" — so the first build is always DRAFT, and `official_blockers` refuses DRAFT.
2. `official_blockers` also requires the `culvert_release` token *before* `op_culvert_output_release` writes it. The op pauses and writes nothing.
3. The row it would write still could not pass `token_valid`, because `summary_hash` is omitted (every sibling official gate sets it). `token_valid` KeyErrors instead of refusing.

Tests hide all three by calling `build_*_workbook(..., draft=False)` and planting a hashed ledger row. After that plant, the op appends a second hashless row and `classify_decisions` reports superseded+stale.

Fix the shared op, add one driver-path test that must go red until the gate works, then re-verify. Do not treat Phase 13 EVAL-03 as the closure path.

---

_Verified: 2026-09-17T12:16:42Z_
_Verifier: Claude (gsd-verifier)_
