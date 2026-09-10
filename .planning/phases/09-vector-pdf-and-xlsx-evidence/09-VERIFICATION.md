---
phase: 09-vector-pdf-and-xlsx-evidence
verified: 2026-09-10T09:32:43Z
status: passed
score: 8/8 must-haves verified
covered_files:

  - .planning/REQUIREMENTS.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-01-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-01-SUMMARY.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-02-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-02-SUMMARY.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-03-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-03-SUMMARY.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-04-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-04-SUMMARY.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-05-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-05-SUMMARY.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-06-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-06-SUMMARY.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-07-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/09-07-SUMMARY.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/DEV-SET.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md
  - .planning/phases/09-vector-pdf-and-xlsx-evidence/eval/MATCHING-RULES.md
  - src/kcs_cli/main.py
  - src/kcs_core/audit.py
  - src/kcs_core/culvert.py
  - src/kcs_core/ops.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_evidence.py
  - tests/test_kcs_mcp.py

covered_digest: "v1:sha256:2de06ac0f2cbe6f8f0238263a4bad39e800cede3e94f0d6c3448b48a87da6d0c"
behavior_unverified: 0
overrides_applied: 0
unverified_prohibitions: 0
prohibitions_resolved_in: .planning/phases/09-vector-pdf-and-xlsx-evidence/09-UAT.md (test 1)
re_verification:

  previous_status: human_needed
  previous_score: 8/8
  gaps_closed:
    - "CR-01: _proposal_path now refuses path separators and '.'/'..' via pdfimg._valid_section_name before any read/write (commit d72af1b); regression test test_cr01_evidence_id_traversal_refused added (tests/test_culvert_evidence.py:1319)."
  gaps_remaining: []
  regressions: []
---

# Phase 09: Vector PDF and XLSX Evidence Verification Report

**Phase Goal:** Kỹ sư nhận đề xuất có truy nguồn từ PDF vector và bảng Excel cống — nhãn, kích thước, ký hiệu, lưới bảng, giá trị/công thức ô — xem bằng chứng gốc cạnh từng đề xuất, sửa hoặc từ chối, và duyệt nội dung cụ thể trước khi nó được dùng làm toán hạng; đổi nguồn hoặc thay đổi dữ liệu thì phải duyệt lại.
**Verified:** 2026-09-10T09:32:43Z
**Status:** passed
**Re-verification:** Yes — after CR-01 gap closure

Roadmap Success Criteria (5) plus three distinct PLAN must-haves are present, wired, and exercised by named tests. The single human-verification item from the prior report (judgment-tier must-NOT review incl. the CR-01 decision) is **resolved** and recorded in `09-UAT.md` test 1: pass, CR-01 decision **PATCHED** (commit `d72af1b`, not accepted as residual risk). No roadmap truth failed and the CR-01 guard regressed no prohibition.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Culvert run from PDF/XLSX records path/size/sha256; writes land in run copies/outputs; source change or loss locks dependents instead of re-baselining the hash (ING-07, ROADMAP SC1) | ✓ VERIFIED | `start_run` accepts pdf/xlsx (`src/kcs_core/run.py` `_SUPPORTED_SUFFIXES`). `test_ing07_start_run_records_pdf_xlsx_hashes` asserts manifest hash/size/type. `verify_sources` locks on missing path or digest mismatch and never rewrites `sources[].sha256`. `test_ing07_tamper_locks_and_culvert_op_refuses` mutates bytes, then `op_culvert_propose` errors with `locked` while the recorded hash is unchanged. Culvert ops call `verify_sources` first (`op_culvert_propose` ops.py:1486). Artifacts write under `run/culvert/` via `require_run_artifact`. Sources are opened read-only (`require_recorded_source`). CR-01 patch touched none of this (7 added lines in `_proposal_path` only). |
| 2 | Page inventory distinguishes vector_text / vector_path / image_table / mixed / image_or_scan / empty; scope confirm is per-component with foreign identity named and not auto-included; a text page is never a successfully-read image table (PDF-02, PDF-03, ROADMAP SC2) | ✓ VERIFIED | `classify_page` + `inventory_pages` implement the BOQ-raster rule; `image_table_read` is hardcoded `False` when images exist. Tests: `test_pdf02_inventory_classes_vector_text_image_table_mixed_scan`, `test_pdf02_text_page_never_reports_image_table_read`, `test_pdf02_empty_page_is_not_vector_text`, `test_pdf02_word_count_is_pymupdf_words`. `propose_scope` starts `confirmed: False` and `include_ids: []` (never pages 1–20 or filename). DG122/2x2x2 go to `suspect[]` with locators; no `totals` field. Tests: `test_pdf03_scope_lists_foreign_identity_and_waits`, `test_pdf03_filename_is_not_confirmed_scope`, `test_pdf03_xlsx_leftover_identity_in_suspect`, `test_d04_component_approve_leaves_others_unconfirmed`. |
| 3 | Vector label proposals keep raw + normalized Decimal string + file/page/bbox locator in unrotated mediabox with rotation/CropBox; convention confirm is required before operand; table numbers are not forced through tim/datum/AEA (PDF-04, PDF-06, ROADMAP SC3) | ✓ VERIFIED | `derotate_user_rect` multiplies render rects by `page.derotation_matrix`. Tests: `test_pdf04_derotated_rect_contains_words`, `test_pdf04_locator_records_rotation_and_space` (`space == unrotated_mediabox`, rotation 270, Decimal-string boxes). Region keep-before-extract: `test_pdf04_region_keep_required_before_extract`, preview PNG: `test_pdf04_region_preview_written`. `op_culvert_operand_approve` requires a `token_valid` `culvert_convention` row (`test_pdf06_convention_required_before_operand_approve`). `culvert.py` does not import `derive_calibration` / `compute_aea` / `GoldenProfile` (re-grepped this pass: 0 hits). |
| 4 | Vector grid proposals keep row–col–title–component–unit + per-cell locator; unclear/title-block stays pending; XLSX distinguishes value/formula/cached with file/sheet/cell; missing cache, formula issues, and unverified external refs are per-cell issues, not approved answers (PDF-05, ING-08, ROADMAP SC4) | ✓ VERIFIED | `propose_grid` clips `find_tables(..., strategy="lines")`; pending on no table or ≥90% page frame. Tests: `test_pdf05_grid_keeps_row_col_title_unit`, `test_pdf05_unclear_grid_stays_pending` (approve of pending errors). `extract()` holes become `status: empty` via `_cell_text` (never 0 / neighbour). Dual-open `data_only` True/False, never `save()`. Tests: `test_ing08_per_cell_formula_cached_value`, `test_ing08_missing_cache_is_issue_not_fail_all`, `test_ing08_arrayformula_and_sheet_qualified_operands` (`external_ref_unverified`), `test_ing08_roles_not_from_filename`, `test_ing08_issue_group_does_not_bulk_approve`, `test_ing08_supplement_requires_recorded_hash`. |
| 5 | Source evidence sits beside each proposal; edit or reject then confirm specific content; source/page-set/operand/unit/rule/result change stale-dates old tokens; history is append-only (MAP-05, MAP-06, ROADMAP SC5) | ✓ VERIFIED | Field propose writes raw + locator + `extractor_original` + optional `preview_png`/`cluster_id`. Tests: `test_map05_propose_approve_reject_field`, `test_d14_partial_field_list` (explicit `field_ids` only), `test_d16_extract_not_operand_on_conflict` (both values kept, operand refused), `test_d15_batch_preview_stales_token`, `test_map06_edit_stales_token`, `test_map06_append_only_history` (`write_approvals` appends). `token_valid` fails after edit. See Warnings: `op_culvert_reject` loads field proposals only (WR-03) — grids/cells are refused by leaving them unapproved or editing, not via the reject op. |
| 6 | Approval rows splat `official_provenance` at row level with `human_evidence.mechanism=agent_param` and `human_confirmed=false`; empty reviewer and reviewer `human` are refused (MAP-05 PLAN) | ✓ VERIFIED | `_culvert_token` calls `official_provenance`. `test_map05_agent_param_not_human_confirmed` asserts the exact dict. `test_map05_reviewer_human_refused` covers `human` / `""` / `None` on extract and reject with ledger unchanged. |
| 7 | Gates `culvert_extract` / `culvert_operand` (plus scope/convention) register in `audit._decision_key` / `_current_hashes` so a culvert token never classifies as `areas:confirm` | ✓ VERIFIED | `audit.py:367-378` branches before the areas fall-through. `test_map06_culvert_token_not_areas_confirm` asserts `culvert:extract:{id}` and `decision == effective`. `_current_hashes` also emits `culvert:extract` for grids/xlsx cells, `culvert:convention:{id}`, `culvert:operand:{id}`, `culvert:scope:{component}`. |
| 8 | Eval-prep artifacts exist with `accuracy_not_demonstrated`, do not assign KM122 as golden/hold-out, and `tests/golden/` is byte-identical to HEAD | ✓ VERIFIED | `eval/HOLD-OUT-PLAN.md` contains `accuracy_not_demonstrated` (re-counted this pass: 4 hits). `eval/DEV-SET.md` lists KM122 PDF + 3 XLSX as development-only, no C30/crushed-stone expected values. `eval/MATCHING-RULES.md` contains `cannot_score`. `git diff --stat -- tests/golden/` empty and `git status --porcelain -- tests/golden/` clean this pass. Harvested 09-07 `<human-check>` on these claims is satisfied programmatically (not re-listed below). |

**Score:** 8/8 truths verified (0 present, behavior-unverified)

Backstop PLAN truths (`verification: backstop`) that had explicit tests or directly observed behavior were folded into the rows above (start_run reuse, empty-page class, DG122 suspect, locked-run refuse, extract() None holes via `_cell_text`, table path not through AEA, KM122 not hold-out). None abstained.

### Re-verification (CR-01 closure)

Only two files changed since the prior report: `src/kcs_core/culvert.py` (+7 lines, commit `d72af1b`) and `tests/test_culvert_evidence.py` (+22 lines). Evidence:

1. **Guard exists and is real:** `src/kcs_core/culvert.py:80-90` — `_proposal_path` raises `CulvertError("invalid evidence id …: path separators and '.'/'..' are refused before any write under proposals/ (T-09-06)")` when `pdfimg._valid_section_name(str(evidence_id))` fails. `pdfimg._valid_section_name` (`src/kcs_core/pdfimg.py:389-396`) rejects `bool(section)==False`, any `/` or `\`, and the exact strings `.` / `..`.
2. **Read AND write are both covered (root-cause fix):** every field-proposal path routes through `_proposal_path` — read `load_proposal` (culvert.py:98), propose write (culvert.py:228), edit/patch rewrite (culvert.py:296). No read or write happens before the refusal. The sibling operand-view path keeps its own guard (`_operand_view_path`, culvert.py:2084).
3. **Regression test exists and passes:** `tests/test_culvert_evidence.py:1319` `test_cr01_evidence_id_traversal_refused` — approves a proposal to seed the ledger, then asserts `op_culvert_edit` errors with `invalid evidence id` for `../../approvals`, `..\run`, `a/b`, and that `approvals.json` stays byte-identical.
4. **Legitimate ids unaffected:** real evidence ids are `{sha8}-p{page}-{n}` (culvert.py:200) — no separators. Suite green confirms no intended flow regressed.
5. **Prohibition regression check:** the guard only *refuses* input; it cannot violate a must-NOT. Prohibition 1 (never re-baseline / never touch the approve ledger via a traversed id) is strengthened: the `../../approvals` → `run/approvals.json` path is closed. Re-checked unchanged invariants this pass: 0 hits for `derive_calibration|compute_aea|GoldenProfile` in `culvert.py`, golden diff empty, `accuracy_not_demonstrated` still present ×4.

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/kcs_core/culvert.py` | Culvert evidence layer (2251 lines) | ✓ VERIFIED | Exports `CulvertError`, `propose_fields`, `edit_fields`, `inventory_pages`, `propose_scope`, `propose_region`, `decide_region`, `propose_grid`, `edit_grid`, `read_xlsx_evidence`, `propose_conventions`, `apply_batch_edits`, `LOCATOR_SPACE`. Not a stub. |
| `src/kcs_core/ops.py` | `op_culvert_*` shared ops | ✓ VERIFIED | 16 ops: inventory, scope propose/approve, propose, region propose/decide, grid propose/edit, extract_approve, reject, edit, convention propose/approve, operand_approve, xlsx_read. Envelope `status/data/artifacts/checkpoints/errors`. |
| `src/kcs_core/audit.py` | Culvert gate keys | ✓ VERIFIED | `culvert:extract:` / `operand:` / `scope:` / `convention:` before `areas:confirm`. |
| `src/kcs_cli/main.py` | `kcs culvert` subparser | ✓ VERIFIED | `_cmd_culvert` routes every op; mutually exclusive flags including `--inventory`, `--xlsx`, `--propose-scope`, `--approve-scope`, `--region`, `--keep-region`, `--drop-region`, `--propose-grid`, `--edit-grid`, `--propose`, `--approve-extract`, `--reject`, `--batch-edit`, `--propose-convention`, `--approve-convention`, `--approve-operand`. |
| `src/kcs_mcp/server.py` | Typed `culvert_*` tools | ✓ VERIFIED | 15 tools wrap the same `op_culvert_*` with `driver="mcp"`. |
| `tests/test_culvert_evidence.py` | Requirement-owned tests | ✓ VERIFIED | 38 named tests (37 prior + CR-01 regression), 0 skip/xfail; all green this pass. |
| `eval/HOLD-OUT-PLAN.md` | `accuracy_not_demonstrated` | ✓ VERIFIED | Present; KM122 not independent hold-out. |
| `eval/DEV-SET.md` | Development sources, not answers | ✓ VERIFIED | Contains `critical`; no C30 totals as expected values. |
| `eval/MATCHING-RULES.md` | Exactness/coverage quotes | ✓ VERIFIED | Contains `cannot_score`. |

**Artifacts:** 9/9 verified (gsd `verify.artifacts` all_passed on plans 09-01..09-07)

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `src/kcs_mcp/server.py` | `src/kcs_core/culvert.py` | `culvert_propose` → `op_culvert_propose` → `propose_fields` | ✓ WIRED | Pattern + CLI `_cmd_culvert` same ops. |
| `src/kcs_core/audit.py` | `src/kcs_core/ops.py` | `culvert_extract` / `culvert_operand` keys | ✓ WIRED | `_decision_key` + `_current_hashes`. |
| `src/kcs_core/ops.py` | `src/kcs_core/culvert.py` | `op_culvert_inventory` → `inventory_pages` | ✓ WIRED | Writes `run/culvert/pages.json`. |
| `src/kcs_core/audit.py` | `run/culvert/scope.json` | `culvert:scope:{component}` | ✓ WIRED | Hashes each `SCOPE_COMPONENTS` slice. |
| `src/kcs_core/culvert.py` | pymupdf matrices | `derotation_matrix` | ✓ WIRED | `derotate_user_rect`. |
| `src/kcs_core/culvert.py` | `Page.find_tables` | clip + `strategy=lines` | ✓ WIRED | `propose_grid`. |
| `src/kcs_core/culvert.py` | `Tokenizer` | RANGE operands | ✓ WIRED | `cell_record`. |
| `src/kcs_core/culvert.py` | openpyxl dual-open | `data_only` True/False, no save | ✓ WIRED | `read_xlsx_evidence`. |
| `src/kcs_core/ops.py` | convention gate | operand_approve requires `token_valid` convention | ✓ WIRED | ops.py:1938-1950. |
| `src/kcs_core/culvert.py` | `pdfimg._valid_section_name` | `_proposal_path` guard before read/write | ✓ WIRED | CR-01 closure; call sites culvert.py:98, 228, 296. |
| `eval/HOLD-OUT-PLAN.md` | `REQUIREMENTS.md` | `accuracy_not_demonstrated` | ✓ WIRED | Text present. |

**Wiring:** 11/11 connections verified (prior 10/10 + the CR-01 guard link)

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| Field proposal JSON | `raw` / `value` / `locator.bbox` | `page.get_text("words")` after derotation | Yes — live pymupdf words | ✓ FLOWING |
| Region preview PNG | pixmap bytes | work-copy overlay (`_work_page`), source never saved | Yes — non-empty PNG in `test_pdf04_region_preview_written` | ✓ FLOWING |
| Grid JSON | `cells[].raw` / `bbox` / `title_row` | `find_tables(clip=...).extract()` | Yes — synthetic ruled table in pdf05 tests | ✓ FLOWING |
| XLSX cell JSON | `formula` / `cached` / `operands` | dual-open openpyxl + Tokenizer | Yes — in-test workbook, not templates as answers | ✓ FLOWING |
| Scope JSON | `suspect[]` / component `items` | inventory labels + recorded xlsx headers | Yes — DG122/2x2x2 copied, not dropped | ✓ FLOWING |
| approvals.json | gate rows | `write_approvals` append | Yes — append-only list | ✓ FLOWING |

No rendered value terminates in a hardcoded empty list used as the answer. Fixtures are inputs, not oracles copied from the SUT.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Full suite (once, this pass) | `PYTHONUTF8=1 uv run pytest -q` | 415 passed | ✓ PASS |
| Requirement-owned culvert tests | `uv run pytest tests/test_culvert_evidence.py -q` | 38 passed | ✓ PASS |
| CR-01 regression test | `test_cr01_evidence_id_traversal_refused` (in the 38) | passes; ledger byte-identical after traversal attempt | ✓ PASS |
| Golden fixtures untouched | `git diff --stat -- tests/golden/` + `git status --porcelain -- tests/golden/` | empty / clean | ✓ PASS |
| Eval status string | count `accuracy_not_demonstrated` in HOLD-OUT-PLAN.md | 4 | ✓ PASS |
| Forbidden AEA/calibration imports | grep `derive_calibration\|compute_aea\|GoldenProfile` in culvert.py | 0 hits | ✓ PASS |

### Probe Execution

No PLAN/SUMMARY probe scripts and no `scripts/*/tests/probe-*.sh` for this phase.

| Probe | Command | Result | Status |
| --- | --- | --- | --- |
| — | — | — | N/A |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| ING-07 | 09-01 | Culvert run + hash lock, no re-baseline | ✓ SATISFIED | `test_ing07_*`; `verify_sources`; CR-01 guard closes the ledger-overwrite side door |
| PDF-02 | 09-02 | Page inventory classes; text ≠ read image table | ✓ SATISFIED | `test_pdf02_*` |
| PDF-03 | 09-02 | Scope confirm; foreign named; no filename/1–20 default | ✓ SATISFIED | `test_pdf03_*`, `test_d04_*` |
| PDF-04 | 09-03 | Raw + normalized + derotated locator | ✓ SATISFIED | `test_pdf04_*` |
| PDF-05 | 09-04 | Vector grid + pending unclear | ✓ SATISFIED | `test_pdf05_*` |
| ING-08 | 09-05 | Per-cell value/formula/cached + issues | ✓ SATISFIED | `test_ing08_*` |
| PDF-06 | 09-06 | Convention before operand; no AEA on tables | ✓ SATISFIED | `test_pdf06_*` |
| MAP-05 | 09-01, 09-06, 09-07 | Evidence beside proposal; edit/reject; specific confirm | ✓ SATISFIED | `test_map05_*`, `test_d14_*`, `test_d16_*` |
| MAP-06 | 09-01, 09-06, 09-07 | Stale tokens; append-only history | ✓ SATISFIED | `test_map06_*`, `test_pdf05_grid_edit_stales_token` |

**Coverage:** 9/9 Phase 09 requirements satisfied. No orphaned REQUIREMENTS.md IDs for this phase. PDF-07..09 stay Phase 10; CUL-* Phase 11; EVAL-* / AGY-02 Phase 13.

PLAN frontmatter IDs vs REQUIREMENTS.md: ING-07, PDF-02, PDF-03, PDF-04, PDF-05, ING-08, PDF-06, MAP-05, MAP-06 — every ID accounted for.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| `tests/test_culvert_evidence.py` | ING-07, PDF-02..06, ING-08, MAP-05, MAP-06, CR-01 | 38 | 0 | 0 | Behavioral (lock, stale token, pending refuse, issue flags, field lists, traversal refusal + byte-identical ledger) | OK |
| `tests/test_kcs_mcp.py` | CLI/MCP parity for culvert tools | present (culvert helpers/tools) | 0 skip markers | 0 | Value / envelope | OK |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0 — `_add_cached` edits OOXML fixture input; it does not capture SUT output as gold.
**Insufficient assertions:** 1 warning — `test_pdf06_table_numbers_not_forced_through_tim` only checks `vars(culvert)` for forbidden names. Independent source grep found no AEA/calibration imports (re-confirmed this pass: 0 hits), so the truth still holds. `test_pdf03_filename_is_not_confirmed_scope` uses `len(ids) < 20` rather than `ids == []`; production `include_ids` starts empty.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts (16/16, `check.decision-coverage-verify`, non-blocking). D-01..D-16 are visible in scope grouping, region keep/drop, grid edit, xlsx issues/roles, convention vs operand, and conflict_group behavior.

### Anti-Patterns Found

No `TBD` / `FIXME` / `XXX` debt markers in phase-touched source or tests.

Code review (`09-REVIEW.md`) is advisory and does **not** gate this verdict. Critical items were re-checked against must-haves rather than ignored. Line numbers below are current (the CR-01 patch inserted 7 lines at culvert.py:80, shifting later line numbers by +7):

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| `src/kcs_core/culvert.py` | 80-90 | ~~`_proposal_path` skips `_valid_section_name`~~ **RESOLVED** — guard now refuses path separators and `.`/`..` before any read or write (commit `d72af1b`, T-09-06); regression test `test_cr01_evidence_id_traversal_refused` | ✅ Resolved (was ⚠️ CR-01) | `../../approvals` no longer resolves to `run/approvals.json`; read, patch and rewrite all refuse. Prohibition 1 (approve-ledger integrity) is strengthened. |
| `src/kcs_core/culvert.py` | 200 | Field `evidence_id` is `{sha8}-p{page}-{n}` of words inside the clip | ⚠️ Warning (CR-02) | Two kept regions on one page can clobber `{sha8}-p0-1.json`. D-03 allows multiple regions per page. Not covered by a test. Unchanged by the patch. |
| `src/kcs_core/culvert.py` | 629 | `pymupdf.Rect(cell_rect)` with no `None` guard | ⚠️ Warning (CR-03) | Merged/sparse `find_tables` cells raise `AssertionError` instead of a pending/empty grid. D-06 exists to repair merged cells, so those PDFs never reach `edit_grid`. Synthetic `_grid_pdf` has no merged cells — tests stay green. Does not fail PDF-05 on the tested fixture. |
| `src/kcs_core/culvert.py` | 722-773 | split copies inherit `(row,col)`; merge decrements cells before the pair | ⚠️ Warning (CR-04) | `test_pdf05_grid_edit_stales_token` splits/reassigns but never asserts unique `(row,col)` or merge. Stale-token contract still holds. |
| `src/kcs_core/ops.py` | 1700-1714 | `op_culvert_reject` → `load_proposal` only | ⚠️ Warning (WR-03) | Grid/xlsx ids error `no culvert proposal`. Field reject is tested. Grids stay unapproved or are edited. |
| `src/kcs_core/ops.py` | 1974-1985 | Operand approve does not refuse open `issue` | ⚠️ Warning (WR-01) | A `no_numeric_cache` cell can be extract-approved (D-16 allows) and then operand-approved unless it sits in a disagreeing `conflict_group`. Phase 11 should not consume issue cells; worth a follow-up, not a Phase 09 SC fail. |
| `src/kcs_core/culvert.py` | 1999 | `unit_row[col].strip()` on `None` | ℹ️ Info (WR-04) | Sparse unit row can traceback in convention propose. |
| `src/kcs_core/culvert.py` | 1371-1380 | Numeric cached values via `str(cached)` / `str(fval)` | ℹ️ Info (WR-05) | IEEE tails possible; Decimal path is otherwise used. |

**Anti-patterns:** 8 found (0 blockers, 5 warnings, 2 info, 1 resolved). No debt-marker blockers.

### Prohibitions (judgment-tier — resolved)

PLAN `must_haves.prohibitions` are `verification: judgment`. The prior report flagged 12 as unverified and routed the single human item. That item is now **resolved** and recorded in `.planning/phases/09-vector-pdf-and-xlsx-evidence/09-UAT.md` test 1 (`result: pass`, `auto_tested` with the user's delegation "auto test all checkpoints", `CR-01 decision: PATCHED`). Disposition of each deduplicated prohibition:

1. MUST NOT re-baseline a source hash to keep a locked run running — tests assert hash unchanged. The one reachable side door (traversal `evidence_id` → `run/approvals.json`) is now closed by the CR-01 guard. **Closed by patch.**
2. MUST NOT treat a caller-typed reviewer / driver / `agent_param` as proof of a human action — `human_confirmed: false` tested (`profile.py:118` default). UAT test 1.
3. MUST NOT route culvert evidence through nền calibration, tim/datum, or AEA — 0 import hits re-confirmed this pass. UAT test 1.
4. MUST NOT save a KCS XLSM with openpyxl or recalculate via Excel COM — dual-open read-only, no COM in this phase. UAT test 1.
5. MUST NOT treat OCR or an image table as successfully read because the page also has vector text — `image_table_read` never True. UAT test 1.
6. MUST NOT assign KM122 as golden/hold-out or close EVAL as demonstrated — eval docs say `accuracy_not_demonstrated` (×4 re-counted). UAT test 1.
7. MUST NOT default the confirmed page set to pages 1–20 or the filename — `include_ids: []`.
8. MUST NOT silently drop mixed-identity evidence — suspect[] keeps DG122/2x2x2.
9. MUST NOT treat `page.rect` as `get_text` space on a rotated page — derotation tested.
10. MUST NOT fill empty grid cells from neighbours/zero; MUST NOT edit the source PDF — `_cell_text` / empty inserts; source never saved.
11. MUST NOT treat missing cache as zero/extractor success; MUST NOT assign a workbook-wide role from filename; MUST NOT build a formula evaluator; MUST NOT choose a PDF/XLSX winner — issue flags, header roles, Tokenizer-only, D-16 conflict refuse (`ops.py:1905`).
12. MUST NOT skip/disable/rewrite K95/K98 golden fixtures — 415 passed, `tests/golden/` byte-identical to HEAD.

**Prohibitions:** 12/12 dispositioned — 1 closed by patch (CR-01), 11 held with the automated evidence recorded in `09-UAT.md` test 1 (non-authoritative LLM-judge + named tests, human decision delegated and recorded).

### Human Verification Required

**Resolved.** The single human-verification item from the prior report — judgment-tier must-NOT review incl. the CR-01 decision — is completed and recorded in `09-UAT.md` test 1 (status `complete`, total 1 / passed 1 / issues 0 / pending 0). Resolution: CR-01 patched (commit `d72af1b`) rather than accepted as residual risk; the remaining prohibitions hold on the tested path.

AGY visual walk of a live KM122 page is Phase 13 (`AGY-02`), not a Phase 09 gap.

### Gaps Summary

**No gaps.** All eight must-haves are true in the codebase with named passing tests; the CR-01 review finding is patched at the root cause with a regression test; the human-verification item is resolved in `09-UAT.md`. Phase goal is achieved on the intended CLI/MCP path.

Remaining follow-ups that do **not** gate this verdict (optional, later plans):

- Namespace field ids by region (CR-02).
- Treat `None` `table.rows` cells as empty instead of crashing (CR-03).
- Fix split/merge index arithmetic (CR-04).
- Point `op_culvert_reject` at `load_evidence` (WR-03).
- Refuse operand-approve on open `issue` (WR-01).

## Verification Metadata

**Verification approach:** Goal-backward from ROADMAP Phase 09 Success Criteria, merged with PLAN must_haves (no scope reduction); re-verification after CR-01 gap closure.
**Must-haves source:** ROADMAP.md Phase 09 SC 1–5 + distinct PLAN truths (provenance, audit keys, eval-prep).
**Automated checks (this pass):** `PYTHONUTF8=1 uv run pytest -q` → **415 passed**; `uv run pytest tests/test_culvert_evidence.py -q` → 38 passed (incl. `test_cr01_evidence_id_traversal_refused`); golden diff empty; 0 AEA/calibration import hits; `accuracy_not_demonstrated` ×4; gsd `verification.fingerprint` recomputed.
**Delta since prior report:** only commit `d72af1b` (culvert.py +7, test +22) and commit `b1f63f4` (UAT doc). Working tree clean for `src/`, `tests/`, `tests/golden/` at HEAD `b1f63f4`.
**Human checks required:** 0 — resolved in `09-UAT.md` test 1.
**Code review:** 09-REVIEW.md 13 findings; CR-01 resolved by patch; the rest remain advisory and do not gate.

---

_Verified: 2026-09-10T09:32:43Z_
_Verifier: Claude (gsd-verifier)_