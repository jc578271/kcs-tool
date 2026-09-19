---
phase: "12"
slug: "reconciliation-and-controlled-outputs"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-19"
---

# Phase 12 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Pairing identity / row_id → filenames under run/culvert/reconcile | Untrusted ids must not escape the run dir | 12-01 |
| results.json qty_native → reconcile takeoff side | Copied value must not be recomputed or replaced by a purchase role | 12-01 |
| Agent reviewer string → later culvert_reconcile token | Unchanged official_provenance; this plan adds no elicitation shortcut | 12-01 |
| Culvert-only run → audit accepted conditions | Domain split must not delete earthwork golden checks | 12-01 |
| New xlsx path → sources / existing outputs | Refuse .xlsm, existing path, locked run | 12-01 |
| group_id / row_ids → rows.json rewrite | Untrusted ids must not escape the run dir or silently approve extra rows | 12-02 |
| reviewer string → culvert_reconcile token | Unchanged official_provenance; no elicitation shortcut | 12-02 |
| adjustment.value → after_adjustment | Must not leak into measured takeoff or expected | 12-02 |
| Surveyed xlsx cells → purchase rule proposal | Locators only; no invented waste/stock/round | 12-03 |
| Approved purchase rule → purchase_qty | Missing field must not become a silent default | 12-03 |
| Takeoff roles → purchase base | Purchase-role lines must not feed design/takeoff base | 12-03 |
| Filename / purchase_qty → expected | Must not become reference authority | 12-04 |
| Closed reference token → later release | Must not license file promotion | 12-04 |
| reviewer → culvert_reference | Unchanged official_provenance | 12-04 |
| New xlsx path → sources / accepted outputs | Refuse existing path, xlsm, locked run | 12-05 |
| Excel COM → PDF bytes | Host only converts; layout already on the workbook | 12-05 |
| export_id → staging files | Must not pick newest-file mtime | 12-05 |
| Staged bytes → accepted output/ | Re-hash vs recorded sha256; never overwrite accepted | 12-06 |
| culvert_reference token → promote | Must not license file release | 12-06 |
| reviewer / skip-gate flag → OFFICIAL | Gate only in op_*; no parser bypass | 12-06 |
| Culvert-only run → accepted audit.json | Must not drop earthwork golden for tabular runs | 12-06 |
| Workbook DRAFT flag → staged export.json | Untrusted if derived from “no release yet”; must come from unresolved quantities/reference/purchase only | 12-07 |
| culvert_release ledger row → promote_set | The hash field is the license over staged sha256s; a missing field must not raise and must not match | 12-07 |
| Agent reviewer string → release op | Existing _official_reviewer_error; this plan adds no skip-gate and no second approve path | 12-07 |
| Closed culvert_reference → files | Step 1 of D-15; must not license promote | 12-07 |
| purchase.json pending/status → workbook DRAFT flag | Untrusted if derived from rows only; a sentinel that lives only in pending must still mark DRAFT | 12-08 |
| purchase.json pending/status → OFFICIAL promote | A non-ok purchase table must not license the whole set even after the rule token exists | 12-08 |
| currently-approved purchase rule table → workbook DRAFT flag | A table computed under a superseded rule must still mark DRAFT | 12-09 |
| currently-approved purchase rule table → OFFICIAL promote | Order numbers that no currently approved rule grounds must not license the whole set | 12-09 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-12-01 | Tampering | build_quantity_workbook | high | mitigate | write_checking refusal ladder; require_run_artifact; test_doc07_draft_markers uses a new path | closed |
| T-12-02 | Tampering | audit._accepted_blockers | high | mitigate | add-alongside discriminator; earthwork golden rows remain when tabular.json exists; test_aud03_culvert_domain_skips_golden | closed |
| T-12-03 | Tampering | propose_rows missing side | high | mitigate | JSON null, never a computed zero; test_rec01_missing_side_is_none | closed |
| T-12-04 | Elevation of Privilege | new ops | high | mitigate | Gate lives in op_*; propose writes no ledger row; no skip-gate parser flag | closed |
| T-12-05 | Spoofing | future approve ops | high | mitigate | Reuse _official_reviewer_error; never set human_evidence | closed |
| T-12-06 | Tampering | row_id / export_id paths | high | mitigate | _valid_section_name + require_run_artifact | closed |
| T-12-10 | Tampering | takeoff side copy | high | mitigate | WR-02 purchase roles unresolved; qty_native copy only | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new pip packages this phase; legitimacy table empty | closed |
| T-12-03 | Tampering | apply_adjustment | high | mitigate | Row-only write; difference stays pre-adjustment; test_rec02_adjustment_isolated | closed |
| T-12-04 | Elevation of Privilege | op_culvert_reconcile_approve | high | mitigate | _official_reviewer_error; write_approvals only after core hash; no skip-gate parser option | closed |
| T-12-05 | Spoofing | approve_group | high | mitigate | Never set human_evidence; empty/human reviewer refused | closed |
| T-12-06 | Tampering | group_id path | high | mitigate | Existing _valid_section_name / require_run_artifact on rows_path | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new pip packages | closed |
| T-12-03 | Tampering | compute_purchase missing fields | high | mitigate | Pending names the field; test_doc05_purchase_pending_missing_field | closed |
| T-12-10 | Tampering | WR-02 roles as base | high | mitigate | Refuse purchase_qty/stock_qty/order_qty as base | closed |
| T-12-04 | Elevation of Privilege | culvert_rule kind purchase | high | mitigate | Reuse existing approve_rule + _official_reviewer_error; compute op writes purchase.json only, no ledger | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new pip packages | closed |
| T-12-04 | Elevation of Privilege | close_reference | high | mitigate | Mandatory-scope fail-closed; reviewer gate; no release token | closed |
| T-12-02 | Tampering | expected from filename | high | mitigate | test_rec03_not_filename_authority; locator+sha256 required | closed |
| T-12-03 | Tampering | WR-04 grid conflict as expected | high | mitigate | Disagreeing conflict_group cannot close | closed |
| T-12-05 | Spoofing | reference close | high | mitigate | Never set human_evidence | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new pip packages | closed |
| T-12-01 | Tampering | workbook builders | high | mitigate | write_checking refusal ladder; test_doc06_no_xlsm_save; test_doc06_source_unchanged | closed |
| T-12-06 | Tampering | export_id paths | high | mitigate | require_run_artifact; select staging by export_id | closed |
| T-12-04 | Elevation of Privilege | output_export | high | mitigate | Export does not write approvals or promote; gate stays in 12-06 ops | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new pip packages | closed |
| T-12-01 | Tampering | promote_set | high | mitigate | Re-hash; unique stems; delete partial copies; test_doc07_whole_set | closed |
| T-12-02 | Tampering | _accepted_blockers | high | mitigate | add-alongside; test_aud03_culvert_accepted plus earthwork regression | closed |
| T-12-04 | Elevation of Privilege | op_culvert_output_release | high | mitigate | paused on blockers; no skip-gate parser option; test_doc07_no_bypass | closed |
| T-12-05 | Spoofing | culvert_release token | high | mitigate | _official_reviewer_error; never set human_evidence; two-step test | closed |
| T-12-06 | Tampering | export_id paths | high | mitigate | require_run_artifact; select by export_id not mtime | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new pip packages | closed |
| T-12-07-01 | Elevation of Privilege | op_culvert_output_build draft flag | high | mitigate | draft_blockers from unresolved quantities/reference/purchase only; audit accepted-list stays out of the workbook flag (D-16). test_doc07_driver_path_release | closed |
| T-12-07-02 | Denial of Service | op_culvert_output_release pre-check vs write_approvals | high | mitigate | official_blockers(..., require_token=False) on the pre-check only; promote_set keeps default True plus release_token_current (D-15, T-12-04). No skip-gate option | closed |
| T-12-07-03 | Spoofing | token_valid dict path / hashless culvert_release row | high | mitigate | write_approvals sets summary_hash(release_payload); token_valid uses token.get so a missing field is False (D-15, T-12-05). test_doc07_token_valid_missing_hash | closed |
| T-12-07-04 | Tampering | DRAFT staged set / stale license | high | mitigate | official_blockers still refuses manifest draft and failed content_check; rewriting a staged member still stale-dates the token (D-14, D-16). test_doc07_release_two_step_token stale half | closed |
| T-12-07-05 | Elevation of Privilege | culvert_reference as release | high | mitigate | reference_blockers stays a separate pre-check; release_token_current only matches gate culvert_release (D-15, Pitfall 7). test_doc07_two_step unchanged | closed |
| T-12-07-06 | Tampering | tests/golden | high | mitigate | git diff --stat -- tests/golden/ empty | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | closed |
| T-12-08-01 | Elevation of Privilege | draft_blockers / official_blockers purchase branch | high | mitigate | Treat purchase pending and file-level status other than ok as unsettled (D-08, D-16). test_doc07_driver_path_pending_purchase_sentinel | closed |
| T-12-08-02 | Tampering | op_culvert_output_release / promote_set | high | mitigate | Non-ok purchase status or nonempty pending keeps the set DRAFT so official_blockers refuses promote; promote_set keeps default token requirement (D-14, D-15) | closed |
| T-12-08-03 | Elevation of Privilege | op_culvert_output_build draft flag | high | mitigate | Keep draft_blockers as the workbook flag; do not retarget onto the audit accepted list (D-16) | closed |
| T-12-08-04 | Elevation of Privilege | culvert_reference as release | high | mitigate | reference_blockers stays a separate pre-check (D-15). test_doc07_two_step unchanged | closed |
| T-12-08-05 | Tampering | tests/golden | high | mitigate | git diff --stat -- tests/golden/ empty | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | closed |
| T-12-09-01 | Elevation of Privilege | draft_blockers / official_blockers / _purchase_unsettled | high | mitigate | Cross-check persisted ok purchase rows against the currently-approved PURCHASE_DECISION_FIELDS (D-08, D-16). test_doc07_driver_path_stale_purchase_rule | closed |
| T-12-09-02 | Tampering | op_culvert_output_release / promote_set | high | mitigate | Field disagreement keeps the set DRAFT so official_blockers refuses promote; promote_set keeps default token requirement (D-14, D-15) | closed |
| T-12-09-03 | Elevation of Privilege | op_culvert_output_build draft flag | high | mitigate | Keep draft_blockers as the workbook flag; do not retarget onto the audit accepted list (D-16) | closed |
| T-12-09-04 | Elevation of Privilege | culvert_reference as release | high | mitigate | reference_blockers stays a separate pre-check (D-15). test_doc07_two_step unchanged | closed |
| T-12-09-05 | Tampering | tests/golden | high | mitigate | git diff --stat -- tests/golden/ empty | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | closed |
| T-12-10-01 | Elevation of Privilege | draft_blockers / official_blockers / _purchase_unsettled field loop | high | mitigate | Treat only None as empty in PURCHASE_DECISION_FIELDS; JSON number 0 / 0.0 equal persisted 0 (D-07, D-08, D-16). test_doc07_driver_path_json_number_zero | closed |
| T-12-10-02 | Tampering | op_culvert_output_release / promote_set | high | mitigate | A current 0 % table can promote; a string-typed field disagreement still keeps DRAFT. promote_set keeps default token requirement (D-14, D-15). test_doc07_driver_path_stale_purchase_rule stays | closed |
| T-12-10-03 | Elevation of Privilege | op_culvert_output_build draft flag | high | mitigate | Keep draft_blockers as the workbook flag; do not retarget onto the audit accepted list (D-16) | closed |
| T-12-10-04 | Elevation of Privilege | culvert_reference as release | high | mitigate | reference_blockers stays a separate pre-check (D-15). test_doc07_two_step unchanged | closed |
| T-12-10-05 | Tampering | tests/golden | high | mitigate | git diff --stat -- tests/golden/ empty | closed |
| T-12-SC | Tampering | npm/pip/cargo installs | high | accept | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-01 | T-12-SC (12-01) | No new pip packages this phase; legitimacy table empty | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-02 | T-12-SC (12-02) | No new pip packages | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-03 | T-12-SC (12-03) | No new pip packages | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-04 | T-12-SC (12-04) | No new pip packages | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-05 | T-12-SC (12-05) | No new pip packages | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-06 | T-12-SC (12-06) | No new pip packages | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-07 | T-12-SC (12-07) | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-08 | T-12-SC (12-08) | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-09 | T-12-SC (12-09) | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |
| AR-10 | T-12-SC (12-10) | No new packages this plan (RESEARCH Package Legitimacy Audit: none) | phase plan (12-RESEARCH Package Legitimacy Audit) | 2026-09-19 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-19 | 57 | 57 | 0 | gsd-secure-phase (short-circuit: register authored at plan time, asvs_level 1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-19
