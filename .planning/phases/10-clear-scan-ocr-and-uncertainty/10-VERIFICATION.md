---
phase: 10-clear-scan-ocr-and-uncertainty
verified: 2026-09-14T10:30:03Z
status: passed
score: 17/17 must-haves verified
covered_files:

  - .planning/REQUIREMENTS.md
  - .planning/ROADMAP.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-01-PLAN.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-01-SUMMARY.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-02-PLAN.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-02-SUMMARY.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-03-PLAN.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-03-SUMMARY.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-04-PLAN.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-04-SUMMARY.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-05-PLAN.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-05-SUMMARY.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-CONTEXT.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-RESEARCH.md
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-REVIEW.md
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/culvert.py
  - src/kcs_core/ocrimg.py
  - src/kcs_core/ops.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_evidence.py
  - tests/test_kcs_mcp.py
  - tests/test_ocr_runtime.py

covered_digest: "v1:sha256:5fe6cc5d539ceed7b497c6d6d55affc73172f2eede45cbf923f077977bd4e0fd"
behavior_unverified: 0
overrides_applied: 0
requirement_ids:

  - PDF-07
  - PDF-08
  - PDF-09
  - PDF-02
  - PDF-05

decision_coverage:
  honored: 12
  total: 12
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 13/16
  gaps_closed:
    - "CLI/MCP OCR propose and grid envelopes list the D-03 original/processed clips and sidecar on artifacts[] when write_region_previews ran — not proposal/grid JSON only"
  gaps_remaining: []
  regressions: []
deferred:

  - truth: "Live OCR quality / word-grouping on a real scanned BOQ (RESEARCH A4, EVAL exactness/coverage)"
    addressed_in: "Phase 13"
    evidence: "EVAL-01/EVAL-02 and AGY-02: hold-out scan accuracy and full AGY E2E. Phase 10 locked accuracy_not_demonstrated; D-12 is an invite, not a measured trial."
advisory:

  - finding: "Error envelopes keep the pre-producer snapshot, so a failure after write_region_previews omits clips already on disk (10-REVIEW WR-01)"
    category: architectural
    reason: "Approved 10-05 contract: except branches keep the before-producer list; ok path re-collects. Missing-runtime spot-check returned artifacts=[]. Re-collect-on-error is a later hardening, not a reverted must-have."
    evidence_status: "none provided — no failing named test; missing-tessdata path is [] as specified"
  - finding: "Named-error tests still do not inspect artifacts[] (10-REVIEW WR-02)"
    category: other
    reason: "test_ocr_empty_runtime_is_error_not_ok and test_ocr_grid_missing_runtime_is_error assert status/error text only. Verifier spot-check observed artifacts=[] on both missing-runtime ops. Test pin is still missing."
    evidence_status: "spot-check passed; named tests still silent on artifacts[]"
unverified_prohibitions:

  - statement: "MUST NOT treat missing OCR runtime as a successful empty scan"
    verification: judgment
    flagged: true
    reason: "Named-error tests pass (test_ocr_empty_runtime_is_error_not_ok, test_ocr_guard_blocks_scan_ops, test_ocr_grid_missing_runtime_is_error). Judgment-tier — human confirmation that a live missing-runtime envelope is never read as ok."
  - statement: "MUST NOT count a manual edit or picked reading as extractor success"
    verification: judgment
    flagged: true
    reason: "test_ocr_manual_edit_not_extractor_success keeps extractor_original.raw. Judgment-tier — confirm a pass-2 pick is an edit, not a rewritten extractor snapshot."
  - statement: "MUST NOT send drawing or dossier bytes off-machine, and MUST NOT auto-install from a scan op"
    verification: judgment
    flagged: true
    reason: "test_ocr_scan_op_no_install sentinels urllib/subprocess; ocr_setup is a separate op. Judgment-tier — confirm no drawing upload on a live confirm path."
  - statement: "MUST NOT invent Tesseract confidence scores or a third guessed reading"
    verification: judgment
    flagged: true
    reason: "test_ocr_no_confidence_key recursive key check; readings are pass 1/2 only. Judgment-tier."
  - statement: "MUST NOT call Page.get_textpage_ocr for extraction"
    verification: judgment
    flagged: true
    reason: "ocrimg.py uses Pixmap.pdfocr_tobytes only; get_textpage_ocr appears in comments, never as a call."
  - statement: "MUST NOT setx TESSDATA_PREFIX or otherwise change machine-wide env"
    verification: judgment
    flagged: true
    reason: "test_ocr_no_setx and live setup wrote per-user tessdata only. Judgment-tier."
  - statement: "MUST NOT guess, fill 0, or copy a neighbour cell/token"
    verification: judgment
    flagged: true
    reason: "Empty-hole and uncertainty code leave raw/value empty. Judgment-tier — CONFIRMED 2026-09-14 by automated UAT (10-UAT.md test 2): holes stayed raw='' / value null / status=empty and no cell value was '0' or a neighbour copy."
  - statement: "MUST NOT auto-fallback vector mojibake to OCR without the switch proposal"
    verification: judgment
    flagged: true
    reason: "propose_ocr_switch never calls ocr_region_words. Judgment-tier — CONFIRMED 2026-09-14 by automated UAT (10-UAT.md test 1): the switch op never invoked OCR (sentinel on ocr_region_words and require_ocr), and it writes only the switch ask, never a method=ocr proposal or an approval. The op originally dropped in-region U+FFFD words (G-10-1, fixed in a6bd4fd)."
  - statement: "MUST NOT call find_tables on a raster/scan clip as the primary grid path"
    verification: judgment
    flagged: true
    reason: "propose_grid_ocr groups words; find_tables remains on vector propose_grid only."
  - statement: "MUST NOT download or write traineddata unless confirm is true"
    verification: judgment
    flagged: true
    reason: "test_ocr_setup_dry_run_no_network; live kcs ocr --setup listed URLs and wrote nothing."
  - statement: "MUST NOT auto-select a page, run, or region after setup (D-12 invite only)"
    verification: judgment
    flagged: true
    reason: "confirm envelope checkpoint is ocr_trial invite; no run/page picker in ocr_setup."
  - statement: "MUST NOT self-elevate or fall back to a machine-wide install if the per-user dest is not writable (D-11 stop)"
    verification: judgment
    flagged: true
    reason: "test_ocr_setup_unwritable_dest_stops. Judgment-tier."
  - statement: "MUST NOT treat missing clips as success"
    verification: judgment
    flagged: true
    reason: "10-05. _ocr_region_artifacts only lists existing prefix files; missing-runtime spot-check artifacts=[]. Judgment-tier — confirm a live named-error envelope is not read as ok because clips were listed."
behavior_unverified_items:

  - truth: "Vector words in a kept region that contain U+FFFD produce a switch proposal (method_from vector, method_to ocr) and a checkpoint asking the user to run --ocr-propose; inventory/propose_fields never auto-OCR the page (D-04)"
    test: "Keep a region whose vector get_text('words') includes U+FFFD; run kcs culvert --ocr-switch; then confirm inventory/propose_fields still do not OCR"
    expected: "run/culvert/ocr/{region_id}.switch.json is written with method_from=vector, method_to=ocr, offending words kept; checkpoint action contains --ocr-propose; no method=ocr proposal from the switch op"
    why_human: "test_ocr_d04_switch_asks_first uses _plain_pdf (ASCII, no U+FFFD) and only asserts a non-empty checkpoint, which the op emits even when needed=false. The switch.json write branch is unexercised. 10-05 did not close this."
    outcome: "RESOLVED by UAT auto-test (10-UAT.md test 1). A real Adobe-Identity Type0 PDF whose word text IS U+FFFD, fully inside the kept region, first reproduced a defect — culvert.py:488 tested rect[3] <= w[3] instead of w[3] <= rect[3], so status=none / words=[] / needed=false and no switch.json was written and the D-04 ask never fired (gap G-10-1). Fixed in a6bd4fd; the tightened test_ocr_d04_switch_asks_first is red on the pre-fix code and green after. Re-run confirms the switch.json write branch, method_from/method_to, offending words kept, needed=true, the --ocr-propose checkpoint, no method=ocr proposal, and no OCR call from inventory/propose_fields."
  - truth: "OCR grid holes stay raw '' / value null / status empty; no 0 and no neighbour fill; a table covering >=90 percent of mediabox stays status pending with a basis (PDF-07, PDF-05 frame guard reused)"
    test: "OCR-grid a kept region whose grouped words leave a blank slot, and a second region whose grouped bbox covers >=90% of the page"
    expected: "Hole cell raw='', value null, status empty, issue empty_cell — never '0' or a neighbour value. Oversized grouping status=pending with a basis and re-propose action"
    why_human: "test_ocr_grid_empty_stays_empty monkeypatches a single word (one row, one column) so the empty-cell branch never runs. The >=90% pending path has no named test. 10-05 did not close this."
    outcome: "RESOLVED by UAT auto-test (10-UAT.md test 2) — PASSED, no defect. Two-band grouping left two holes, each raw='' / value null / status=empty / issue=empty_cell with no uncertainty reasons; no cell value was '0' or a copied neighbour; a grouped bbox at 100 percent of the mediabox gave status=pending with the PDF-05 >=90 percent page-frame basis; a small grouping stayed status=proposed (the guard is not a default)."
human_verification:

  - test: "Keep a region whose vector get_text('words') includes U+FFFD; run kcs culvert --ocr-switch; then confirm inventory/propose_fields still do not OCR"
    expected: "run/culvert/ocr/{region_id}.switch.json is written with method_from=vector, method_to=ocr, offending words kept; checkpoint action contains --ocr-propose; no method=ocr proposal from the switch op"
    why_human: "test_ocr_d04_switch_asks_first uses ASCII _plain_pdf and only asserts checkpoints (always emitted). Presence of propose_ocr_switch cannot prove the write branch."
    outcome: "CLOSED 2026-09-14 by automated UAT (10-UAT.md test 1) — initially found defect G-10-1 (inverted y1 containment at culvert.py:488), fixed in a6bd4fd and re-verified green."
  - test: "OCR-grid a kept region whose grouped words leave a blank slot, and a second region whose grouped bbox covers >=90% of the page"
    expected: "Hole cell raw='', value null, status empty, issue empty_cell — never '0' or a neighbour value. Oversized grouping status=pending with a basis and re-propose action"
    why_human: "test_ocr_grid_empty_stays_empty never creates a hole; >=90% pending is coded, not named-tested."
    outcome: "CLOSED 2026-09-14 by automated UAT (10-UAT.md test 2) — PASSED, no defect."
---

# Phase 10: Clear-Scan OCR and Uncertainty Verification Report

**Phase Goal:** Kỹ sư đọc được nhãn và lưới bảng từ scan rõ hoặc bảng ảnh nhúng bằng đường OCR cục bộ có duyệt, thấy rõ trạng thái khả năng OCR trên máy, và luôn được chỉ ra những chỗ mờ/méo/mơ hồ để sửa hoặc thay nguồn — công cụ không bao giờ đoán hộ.
**Verified:** 2026-09-14T10:30:03Z
**Status:** human_needed
**Re-verification:** Yes — after gap closure (plan 10-05, commits 9944e20..d9a3d12)

The prior blocking gap is closed. `op_culvert_ocr_propose` and `op_culvert_ocr_grid_propose` re-collect `_ocr_region_artifacts` after the producer returns; two producer-free tests and an in-process spot-check list the D-03 original/processed pair and sidecar on the first ok envelope, and those paths exist on disk. ROADMAP SC1–SC3 still hold in the core. Two previously recorded behavior-unverified truths (U+FFFD switch.json write; OCR-grid empty-hole / >=90% pending) were out of 10-05 scope and still have no test that exercises the branch. Judgment-tier prohibitions remain flagged.

10-05 PLAN backstop ("PDF-07/PDF-09 unclassified probe owned by 10-01..10-04") is a scoping constraint, not a product truth — 10-05 did not re-derive probes. Not scored.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Engineer gets OCR label and grid proposals with locator to original image/page and can edit/approve; manual entry is a sourced correction, not extractor success (PDF-07, ROADMAP SC1) | ✓ VERIFIED | Regression: `propose_fields_ocr` / `propose_grid_ocr` write method=ocr into `culvert/proposals/` and `culvert/grids/`. `test_ocr_proposal_method_extractor_original`, `test_ocr_manual_edit_not_extractor_success`, `test_ocr_extract_approve_existing_gate`, `test_ocr_grid_extractor_original` still present. MCP `culvert_ocr_propose` / `culvert_ocr_grid_propose` wrap the same ops. |
| 2 | Engineer sees OCR capability on the machine; missing component/language is a named scan-op error; vector-only still works; missing OCR is never a successful empty scan (PDF-08, ROADMAP SC2) | ✓ VERIFIED | Live `uv run kcs ocr --status`: engine pymupdf-bundled-tesseract, vie/eng true, missing [], smoke ok. `test_ocr_missing_names_component`, `test_ocr_guard_blocks_scan_ops`, `test_ocr_guard_leaves_vector_unblocked`, `test_ocr_empty_runtime_is_error_not_ok`, `test_ocr_grid_missing_runtime_is_error` pass in this pass (OCR+MCP modules 87 passed). |
| 3 | Engineer is shown blur/skew/mojibake/ambiguous number-unit/missing fields; the tool never guesses, fills 0, copies a neighbour, or silently promotes low-confidence values (PDF-09, ROADMAP SC3) | ✓ VERIFIED | Closed reasons still on proposals (`pass1_pass2_differ`, `ocr_char_unclear`, `missing_unit`, `source_unclear`); `test_ocr_uncertainty_no_zero_no_neighbor` and `test_ocr_no_confidence_key` pass. No `confidence`/`probability` keys in production writers. CR-02/CR-03 remain warnings (detector quality, do not fill values). |
| 4 | `ocr_status` observes pymupdf version, tessdata dir, vie/eng presence, and a smoke OCR only when both language files exist; it never returns a stale 'not installed' note | ✓ VERIFIED | `ocrimg.ocr_status` rebuilds the dict every call. Live status on this machine matches `%LOCALAPPDATA%/kcs-tool/tessdata`. `test_ocr_status_observes_runtime` passes. |
| 5 | Scan/OCR ops never call urllib/httpx/requests or subprocess setx; install-support is a separate confirm op (PDF-08, D-09..D-11) | ✓ VERIFIED | `test_ocr_scan_op_no_install`, `test_ocr_setup_dry_run_no_network`, `test_ocr_no_setx` still in `tests/test_ocr_runtime.py`. `ocr_setup` remains the only `urlopen` site. |
| 6 | OCR label proposals reuse `run/culvert/proposals/{id}.json` with method ocr, extractor_original, locator.space unrotated_mediabox, locator.ocr chain, readings[] of observed passes only | ✓ VERIFIED | `test_ocr_proposal_method_extractor_original` passed this pass. |
| 7 | `propose_fields_ocr` runs exactly one light pass on a pixmap COPY (grayscale + gamma 1.5), records ops on readings pass 2, never loops or deskews | ✓ VERIFIED | `test_ocr_light_pass_once` still asserts `ocr_region_words` called twice. `light_process_copy` unchanged. Op layer still defaults `light=True`. |
| 8 | No OCR artifact contains a confidence or probability key; disagreement/U+FFFD/missing-unit/empty become closed uncertainty strings, not a third guessed reading | ✓ VERIFIED | `test_ocr_no_confidence_key` passed this pass. Pass-2 joins `readings[]`; `extractor_original` stays pass-1. |
| 9 | Side-by-side run artifacts exist: original clip PNG, processed PNG, and a JSON listing applied ops; locators still point at the source page/hash via the ocr transform chain (D-03 files) | ✓ VERIFIED | `write_region_previews` still writes `{rid}.original.pass1.png`, `{rid}.processed.pass2.png`, `{rid}.json`. Spot-check 2026-09-14: those three files existed on disk after a cold `op_culvert_ocr_propose` / `op_culvert_ocr_grid_propose`. |
| 10 | CLI/MCP OCR propose and grid envelopes list those D-03 clips on `artifacts[]` when `write_region_previews` ran — not proposal/grid JSON only (PLAN 10-02 key link; 10-05 gap closure) | ✓ VERIFIED | Was FAILED. `ops.py` 1656 / 1871 re-assign `previews = _ocr_region_artifacts(...)` after `propose_fields_ocr` / `propose_grid_ocr`. `test_ocr_side_by_side_artifacts` body has no `propose_fields_ocr` call; `test_ocr_grid_first_success_artifacts` is new and calls only the grid op. Both passed. Spot-check: listed paths `endswith` the three D-03 suffixes and `Path.is_file()` is true on a cold first success for both ops. CLI/MCP wrappers unchanged — they return this envelope. |
| 11 | Vector words in a kept region that contain U+FFFD produce a switch proposal (method_from vector, method_to ocr) and a checkpoint asking `--ocr-propose`; inventory/propose_fields never auto-OCR (D-04) | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Code still writes `{rid}.switch.json` only when `chr(0xFFFD)` is in contained vector words (`culvert.py` 515–521) and never calls `ocr_region_words`. `test_ocr_d04_switch_asks_first` still uses ASCII `_plain_pdf` and only asserts `checkpoints`. 10-05 did not touch this. |
| 12 | `propose_grid_ocr` from a kept region writes `grids/{region_id}.json` with method ocr, per-cell bbox/locator in unrotated_mediabox, title/unit nomination, extractor_original of ALL cells, always two-pass + previews; never `find_tables` on raster | ✓ VERIFIED | `test_ocr_grid_extractor_original` passed. `find_tables` only in vector `propose_grid` (line 862). `require_ocr` first. |
| 13 | OCR grid holes stay raw '' / value null / status empty; no 0 / neighbour fill; >=90% mediabox grouping stays pending with a basis | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Empty-slot branch still exists (`issue: empty_cell`, `culvert.py` 1134–1145). `test_ocr_grid_empty_stays_empty` still uses one monkeypatched word so no hole is created. >=90% pending is coded (1069–1073), not named-tested. 10-05 did not touch this. |
| 14 | `group_issues` re-reads `grids/*.json` as well as xlsx and buckets raster causes without dropping xlsx groups; blocks_calc causes sort first | ✓ VERIFIED | `group_issues` None-path still globs grids + method=ocr proposals. `test_ocr_group_issues_raster_causes` still in suite. Warning unchanged: OCR ops never call `group_issues`; `op_culvert_xlsx_read` still passes xlsx-only cells. |
| 15 | Inventory image records include placement bbox and transform from `get_image_info`; `image_table_read` stays false (PDF-07, PDF-02) | ✓ VERIFIED | `image_table_read = False` still hardcoded (`culvert.py` 1580, 1586). `test_ocr_inventory_image_bbox` still present. |
| 16 | `op_ocr_setup(confirm=False)` dry-run lists dest/official URLs/languages and does not network or write; `confirm=True` writes only vie/eng under the per-user dest, records ocr.json, re-runs ocr_status, never setx; success envelope is ocr_trial invite only (D-09..D-12) | ✓ VERIFIED | `test_ocr_setup_dry_run_no_network` passed this pass. Live `kcs ocr --status` shows vie/eng + smoke ok from the 10-04 approved confirm. Do not re-run `--confirm`. |
| 17 | Named-error envelopes still list only pre-existing `culvert/ocr/` files collected before the producer; success is never claimed by fabricating clip paths that `write_region_previews` did not write (10-05) | ✓ VERIFIED | Except branches assign the before-producer `previews` list (`ops.py` 1635/1648–1652 and 1854/1862–1867). `_ocr_region_artifacts` only returns `iterdir()` names with `{rid}.` prefix. Spot-check: missing tessdata → `artifacts=[]` on both field and grid ops. First-success listed paths existed on disk (not invented strings). Named-error tests still do not assert `artifacts[]` (advisory WR-02). |

**Score:** 15/17 truths verified (2 present, behavior-unverified)

### Deferred Items

| # | Item | Addressed In | Evidence |
|---|------|-------------|----------|
| 1 | Live OCR quality / word-grouping on a real scanned BOQ (RESEARCH A4) | Phase 13 | EVAL-01/EVAL-02 hold-out scan accuracy; AGY-02 E2E. Phase 10 does not claim ≥95%/≥70%. |

Truths 11 and 13 are not deferred — no later-phase success criterion names the U+FFFD switch.json write or the empty-cell / >=90% pending branches.

### Advisory (New Scope, Unevidenced)

New-scope findings from Step 7 with no deterministic evidence — reported, not blocking, do not revert the closed D-03 gap.

| # | Finding | Category | Why Advisory |
|---|---------|----------|--------------|
| 1 | Error envelopes keep the pre-producer snapshot (WR-01) | architectural | 10-05 contract; missing-runtime artifacts=[] ; no failing test |
| 2 | Named-error tests never inspect `artifacts[]` (WR-02) | other | Spot-check passed; pin still missing in pytest |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/ocrimg.py` | OcrError, require_ocr, ocr_status, ocr_region_words, light_process_copy, ocr_setup, write_region_previews | ✓ VERIFIED | Unchanged this round; clip-OCR via pdfocr_tobytes; no get_textpage_ocr call |
| `src/kcs_core/culvert.py` | propose_fields_ocr, propose_ocr_switch, propose_grid_ocr, group_issues raster, inventory bbox | ✓ VERIFIED | Unchanged this round; find_tables not used on raster |
| `src/kcs_core/ops.py` | op_ocr_status, op_ocr_setup, op_culvert_ocr_propose, op_culvert_ocr_switch_propose, op_culvert_ocr_grid_propose | ✓ VERIFIED | 10-05: success path re-collects `_ocr_region_artifacts` after the producer (1656, 1871). Except branches keep the before-producer list. |
| `src/kcs_cli/main.py` | `kcs ocr --status/--setup`, culvert `--ocr-propose/--ocr-switch/--ocr-grid` | ✓ VERIFIED | Unchanged; exclusive `--status`/`--setup`; `--confirm` on setup |
| `src/kcs_mcp/server.py` | ocr_status, ocr_setup, culvert_ocr_propose, culvert_ocr_switch_propose, culvert_ocr_grid_propose | ✓ VERIFIED | Each wraps exactly one op (lines 636–689) |
| `tests/test_ocr_runtime.py` | Wave 0 runtime + setup + mapping | ✓ VERIFIED | Collected in 87-passed OCR+MCP run |
| `tests/test_culvert_evidence.py` | OCR evidence names + first-success D-03 envelope tests | ✓ VERIFIED | `test_ocr_side_by_side_artifacts` rewritten (no producer pre-call); `test_ocr_grid_first_success_artifacts` added. Truths 11/13 test bodies still weak. |
| `pyproject.toml` | `requires_tessdata` marker | ✓ VERIFIED | Marker present; no new pip packages |

**Artifacts:** 8/8 exist, substantive, wired. D-03 envelope listing now wired on first success.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/kcs_mcp/server.py` | `src/kcs_core/ocrimg.py` | ocr_status tool → op_ocr_status → ocr_status; culvert_ocr_propose → propose_fields_ocr → ocr_region_words | ✓ WIRED | server.py 636–677 |
| `src/kcs_core/culvert.py` | `src/kcs_core/ocrimg.py` | propose_fields_ocr calls require_ocr then ocr_region_words; proposals/ store | ✓ WIRED | |
| `src/kcs_core/culvert.py` | `src/kcs_core/ocrimg.py` | propose_fields_ocr light_process_copy + write_region_previews | ✓ WIRED | Files land under run/culvert/ocr/ |
| `src/kcs_core/ops.py` | `src/kcs_core/ocrimg.py` | op_culvert_ocr_propose success concatenates `_ocr_region_artifacts` AFTER propose_fields_ocr returns | ✓ WIRED | Was NOT_WIRED. Re-collect at 1656. `test_ocr_side_by_side_artifacts` + disk `Path.is_file()` on the three D-03 suffixes. `gsd_run query verify.key-links` 10-05-PLAN: 2/2 pattern-verified (pattern alone was the prior false pass — tests + disk check are the real evidence). |
| `src/kcs_core/ops.py` | `src/kcs_core/culvert.py` | op_culvert_ocr_switch_propose → propose_ocr_switch | ✓ WIRED | |
| `src/kcs_core/ops.py` | `src/kcs_core/culvert.py` | op_culvert_ocr_grid_propose → propose_grid_ocr; success concatenates `_ocr_region_artifacts` AFTER the producer | ✓ WIRED | Re-collect at 1871. `test_ocr_grid_first_success_artifacts` + disk check. |
| `src/kcs_core/culvert.py` | `src/kcs_core/ocrimg.py` | propose_grid_ocr require_ocr + two ocr_region_words + write_region_previews; no find_tables | ✓ WIRED | |
| `src/kcs_mcp/server.py` | `src/kcs_core/ocrimg.py` | ocr_setup tool → op_ocr_setup → ocr_setup; confirm default false | ✓ WIRED | |

**Wiring:** 8/8 connections hold.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `ocr_status` | languages / missing / smoke | live tessdata files + optional pdfocr_tobytes | Yes (vie/eng present, smoke ok) | ✓ FLOWING |
| `propose_fields_ocr` | readings / raw / locator.ocr | `ocr_region_words` → pymupdf pdfocr_tobytes (or monkeypatch in unit tests) | Yes | ✓ FLOWING |
| `propose_grid_ocr` | cells[] | pass-1 word grouping, not find_tables | Yes | ✓ FLOWING |
| `write_region_previews` | pass1/pass2 PNG | `clip_light_pair` pixmap bytes | Yes — spot-check wrote real PNGs | ✓ FLOWING |
| `op_culvert_ocr_propose` artifacts[] | preview paths | `_ocr_region_artifacts` AFTER producer | First-success lists existing D-03 files | ✓ FLOWING |
| `op_culvert_ocr_grid_propose` artifacts[] | preview paths | same re-collect | First-success lists existing D-03 files beside grids/{rid}.json | ✓ FLOWING |
| `ocr_setup` confirm | vie/eng traineddata | hardcoded tesseract-ocr/tessdata_fast URLs | Installed prior session; ocr.json sha256 | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| First-success field envelope | `PYTHONUTF8=1 uv run pytest tests/test_culvert_evidence.py::test_ocr_side_by_side_artifacts -q` | passed | ✓ PASS |
| First-success grid envelope | `...::test_ocr_grid_first_success_artifacts -q` | passed | ✓ PASS |
| Named-error field/grid | `...::test_ocr_empty_runtime_is_error_not_ok` and `...::test_ocr_grid_missing_runtime_is_error` | 2 passed | ✓ PASS |
| D-03 paths exist on cold first success; missing-runtime artifacts=[] | in-process `op_culvert_ocr_propose` / `op_culvert_ocr_grid_propose` | FIELD/GRID_OK listed three D-03 files with `Path.is_file()` true; FIELD_ERR/GRID_ERR `artifacts=[]` | ✓ PASS |
| Live OCR diagnostic | `PYTHONUTF8=1 uv run kcs ocr --status` | status ok; vie/eng true; missing []; smoke ok | ✓ PASS |
| Regression named tests | pytest 7 names (proposal method, manual edit, no confidence, guard block/unblock, status observes, setup dry-run) | 7 passed | ✓ PASS |
| Phase 10 modules | `PYTHONUTF8=1 uv run pytest tests/test_ocr_runtime.py tests/test_culvert_evidence.py tests/test_kcs_mcp.py -q` | 87 passed | ✓ PASS |
| `tests/golden/` | `git diff --stat -- tests/golden/` | empty | ✓ PASS |
| Full workspace suite | `PYTHONUTF8=1 uv run pytest -q` | aborted in `tests/test_office.py::test_clone_package_parts` with Windows COM `0x80010108` after ~50% dots — not a Phase 10 file | ? SKIP (unrelated host COM) |

### Probe Execution

No `scripts/*/tests/probe-*.sh` and no phase-declared probe scripts. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| PDF-07 | 10-01, 10-02, 10-03, 10-05 | Local OCR label/grid proposals with locator; manual is an edit | ✓ SATISFIED | Producers + edit/approve tests + first-success D-03 envelope listing. CR-04 can still clobber two regions on one page (warning). |
| PDF-08 | 10-01, 10-03, 10-04 | Live OCR capability; missing component named; vector-only lives | ✓ SATISFIED | Live status + named-error tests + setup dry-run. REQUIREMENTS.md still says "Gaps Found" for PDF-08 — that is stale process state from the prior `gaps_found` verification, not a code gap. |
| PDF-09 | 10-02, 10-03, 10-05 | Show unclear places; never guess/fill 0/neighbour | ✓ SATISFIED | Uncertainty reasons + no-confidence tests. Empty-hole / >=90% paths untested (truth 13, human). CR-02/CR-03 degrade detector quality (warnings). |
| PDF-02 | 10-03 (cross-ref; Phase 09 owner) | Inventory classes; text page never a read image table | ✓ SATISFIED | `image_table_read` stays False; bbox/transform added. |
| PDF-05 | 10-03 (cross-ref; Phase 09 owner) | Grid row–col–title–unit; unclear/title-block stays pending | ✓ SATISFIED | Vector grid unchanged; OCR reuses >=90% pending guard in code (path untested — truth 13). |

No orphaned Phase 10 IDs. REQUIREMENTS.md maps PDF-07/08/09 to Phase 10.

### Decision Coverage

All 12 trackable CONTEXT.md decisions (D-01..D-12) are honored by shipped artifacts (`gsd_run query check.decision-coverage-verify`: honored 12 / total 12). Non-blocking. D-03 is now on the first-success envelope as well as on disk.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_ocr_runtime.py | PDF-08 | 10 | 0 (`requires_tessdata` mapping skip-guard is host-conditional; tessdata is present here) | no | value / behavioral | OK |
| tests/test_culvert_evidence.py OCR names | PDF-07/09 | 15 named (incl. `test_ocr_grid_first_success_artifacts`) | 0 | no | mixed | 2 weak (see below) |
| tests/test_kcs_mcp.py parity/typed | PDF-07/08 | 4 named | 0 | no | value (envelope equality) | OK |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 2 → WARNING (was 3; `test_ocr_side_by_side_artifacts` no longer pre-calls the producer)

- `test_ocr_d04_switch_asks_first` never injects U+FFFD
- `test_ocr_grid_empty_stays_empty` never creates a hole; `test_ocr_group_issues_raster_causes` only asserts `ocr_uncertain`
- `test_ocr_side_by_side_artifacts` still has a dead `assert any("processed" in a)` after the processed.pass2.png suffix assert (10-REVIEW IN-01, info)

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/kcs_core/ops.py | 1635, 1854 | Before-producer `_ocr_region_artifacts` kept on except branches | 📋 Advisory | 10-05 contract. WR-01: a failure after `write_region_previews` omits on-disk clips. Not a carried-forward gap; no failing test. |
| tests/test_culvert_evidence.py | 1499–1515, 1661–1678 | Named-error tests ignore `artifacts[]` | 📋 Advisory | WR-02. Verifier spot-check saw `[]`. |
| src/kcs_core/culvert.py | 54 then 785 | `_UNIT_TOKENS` rebound to BOQ count-unit tuple | ⚠️ Warning | CR-02. Unchanged this round (`culvert.py` not in 10-05 diff). Does not fill 0. |
| src/kcs_core/culvert.py | 1107–1130 | `column_alignment` from word-count vs title length after hole padding | ⚠️ Warning | CR-03. Over-flags, does not guess. |
| src/kcs_core/culvert.py | 367–368 | evidence_id `{sha8}-p{page}-ocr{n}` | ⚠️ Warning | CR-04 two-region clobber. Grids use region_id. |
| src/kcs_core/ops.py | 1611–1681, 1837–1892 | OCR ops never call `group_issues` | ⚠️ Warning | Raster causes stay on proposal/grid JSON until something else regroups |
| src/kcs_core/ops.py | 2272 area | `group_issues(run_dir, read["cells"])` xlsx-only replace | ⚠️ Warning | Later xlsx read can drop raster groups |
| tests/test_culvert_evidence.py | 1720 | Dead `assert any("processed" in a)` | ℹ️ Info | IN-01; does not hide a miss — the three suffix asserts sit above it |

No TBD/FIXME/XXX debt markers in phase-modified production files.

### 10-REVIEW.md weighing (incremental 10-05)

| ID | Makes a ROADMAP SC untrue? | Disposition |
| -- | --- | --- |
| Prior CR-01 first-success artifacts[] | Closed on ok path | ✓ gap closed (truth 10) |
| WR-01 error-path pre-producer snapshot | No — specified 10-05 behavior; missing-runtime is [] | 📋 Advisory |
| WR-02 named-error tests skip artifacts[] | No — spot-check covers the cold missing-runtime case | 📋 Advisory |
| IN-01 dead assert | No | ℹ️ Info |
| CR-02 / CR-03 / CR-04 | Unchanged; not 10-05 | ⚠️ Warning (carried) |

### Human Verification Required

### 1. D-04 U+FFFD switch.json write (truth 11)

**Test:** Keep a region whose vector `get_text("words")` includes U+FFFD; run `kcs culvert --ocr-switch`; then confirm inventory / propose_fields still do not OCR.
**Expected:** `run/culvert/ocr/{region_id}.switch.json` with `method_from=vector`, `method_to=ocr`, offending words kept; checkpoint action contains `--ocr-propose`; no method=ocr proposal from the switch op.
**Why human:** The named test never injects U+FFFD; checkpoints fire even when `needed=false`.

### 2. OCR-grid empty hole and >=90% pending (truth 13)

**Test:** OCR-grid a kept region whose grouped words leave a blank slot, and a second region whose grouped bbox covers >=90% of the page.
**Expected:** Hole cell `raw=''`, `value` null, `status=empty`, `issue=empty_cell` — never `'0'` or a neighbour value. Oversized grouping `status=pending` with a basis and re-propose action.
**Why human:** The named empty test is one word / one cell; the >=90% branch has no named test.

Harvested 10-04 `<human-check>` (permit tessdata_fast download) is already done on this machine: `kcs ocr --status` reports vie/eng with smoke ok. Do not re-run `--confirm`.

Real-scan BOQ quality is deferred to Phase 13 EVAL/AGY-02.

Judgment-tier prohibitions remain flagged in `unverified_prohibitions` (interactive — not a silent pass). They do not reopen the closed D-03 gap.

### Gaps Summary

None blocking. Prior truth 10 / key-link NOT_WIRED is closed by 10-05 (re-collect after producer + producer-free tests + disk existence spot-check). Remaining work is human confirmation of two unexercised branches and the standing judgment-tier must-NOTs.

---

_Verified: 2026-09-14T10:30:03Z_
_Verifier: Claude (gsd-verifier)_
