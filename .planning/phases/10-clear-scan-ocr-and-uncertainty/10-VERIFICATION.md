---
phase: 10-clear-scan-ocr-and-uncertainty
verified: 2026-09-14T11:05:00Z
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
  - .planning/phases/10-clear-scan-ocr-and-uncertainty/10-UAT.md
  - pyproject.toml
  - src/kcs_cli/main.py
  - src/kcs_core/culvert.py
  - src/kcs_core/ocrimg.py
  - src/kcs_core/ops.py
  - src/kcs_mcp/server.py
  - tests/test_culvert_evidence.py
  - tests/test_kcs_mcp.py
  - tests/test_ocr_runtime.py
covered_digest: "v1:sha256:a4ac28088f00f02dee624f09d340560c99c7d27618e2e5f1522bd22954603fbb"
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
  previous_status: passed
  previous_score: 15/17
  gaps_closed:
    - "Truth 11: U+FFFD switch.json write — prior body PRESENT_BEHAVIOR_UNVERIFIED (ASCII fixture, checkpoints-only). a6bd4fd flipped propose_ocr_switch y1 to match propose_fields:206 (G-10-1) and tightened test_ocr_d04_switch_asks_first onto a real U+FFFD word; that named test plus a no-OCR sentinel now exercise the write branch."
    - "Truth 13: OCR-grid empty-hole / >=90% pending — prior body PRESENT_BEHAVIOR_UNVERIFIED (one-word monkeypatch, no hole). UAT test 2 and a verifier spot-check now run two-band grouping and a 100% mediabox union through propose_grid_ocr."
  gaps_remaining: []
  regressions: []
deferred:
  - truth: "Live OCR quality / word-grouping on a real scanned BOQ (RESEARCH A4, EVAL exactness/coverage)"
    addressed_in: "Phase 13"
    evidence: "EVAL-01/EVAL-02 and AGY-02: hold-out scan accuracy and full AGY E2E. Phase 10 locked accuracy_not_demonstrated; D-12 is an invite, not a measured trial."
advisory:
  - finding: "Error envelopes keep the pre-producer snapshot, so a failure after write_region_previews omits clips already on disk (10-REVIEW WR-01)"
    category: architectural
    reason: "Approved 10-05 contract: except branches keep the before-producer list; ok path re-collects. Missing-runtime tests still return artifacts=[]. Re-collect-on-error is later hardening, not a reverted must-have."
    evidence_status: "none provided — no failing named test; missing-tessdata path is [] as specified"
  - finding: "Named-error tests still do not inspect artifacts[] (10-REVIEW WR-02)"
    category: other
    reason: "test_ocr_empty_runtime_is_error_not_ok and test_ocr_grid_missing_runtime_is_error assert status/error text only. Test pin is still missing."
    evidence_status: "named tests still silent on artifacts[]; first-success tests pin the ok path"
unverified_prohibitions:
  - statement: "MUST NOT treat missing OCR runtime as a successful empty scan"
    verification: judgment
    flagged: true
    reason: "Named-error tests pass (test_ocr_empty_runtime_is_error_not_ok, test_ocr_guard_blocks_scan_ops, test_ocr_grid_missing_runtime_is_error). Judgment-tier — not re-queued after UAT complete."
  - statement: "MUST NOT count a manual edit or picked reading as extractor success"
    verification: judgment
    flagged: true
    reason: "test_ocr_manual_edit_not_extractor_success keeps extractor_original.raw. Judgment-tier."
  - statement: "MUST NOT send drawing or dossier bytes off-machine, and MUST NOT auto-install from a scan op"
    verification: judgment
    flagged: true
    reason: "test_ocr_scan_op_no_install sentinels urllib/subprocess; ocr_setup is a separate op. Judgment-tier."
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
    flagged: false
    reason: "CONFIRMED 2026-09-14: UAT test 2 (12/12) and verifier spot-check — hole raw='' / value None / status=empty / issue=empty_cell; no cell value was '0' or a neighbour copy."
  - statement: "MUST NOT auto-fallback vector mojibake to OCR without the switch proposal"
    verification: judgment
    flagged: false
    reason: "CONFIRMED 2026-09-14: test_ocr_d04_switch_asks_first (green after a6bd4fd) writes switch.json and no method=ocr proposal; verifier sentinel showed inventory/propose_fields ocr_calls=0. G-10-1 inverted y1 is fixed."
  - statement: "MUST NOT call find_tables on a raster/scan clip as the primary grid path"
    verification: judgment
    flagged: true
    reason: "propose_grid_ocr groups words; find_tables remains on vector propose_grid only (culvert.py:862)."
  - statement: "MUST NOT download or write traineddata unless confirm is true"
    verification: judgment
    flagged: true
    reason: "test_ocr_setup_dry_run_no_network; live kcs ocr --setup listed URLs and wrote nothing."
  - statement: "MUST NOT auto-select a page, run, or region after setup (D-12 invite only)"
    verification: judgment
    flagged: true
    reason: "confirm envelope checkpoint is ocr_trial invite (ops.py:1590); no run/page picker in ocr_setup."
  - statement: "MUST NOT self-elevate or fall back to a machine-wide install if the per-user dest is not writable (D-11 stop)"
    verification: judgment
    flagged: true
    reason: "test_ocr_setup_unwritable_dest_stops. Judgment-tier."
  - statement: "MUST NOT treat missing clips as success"
    verification: judgment
    flagged: true
    reason: "10-05. _ocr_region_artifacts only lists existing prefix files. Judgment-tier."
---

# Phase 10: Clear-Scan OCR and Uncertainty Verification Report

**Phase Goal:** Kỹ sư đọc được nhãn và lưới bảng từ scan rõ hoặc bảng ảnh nhúng bằng đường OCR cục bộ có duyệt, thấy rõ trạng thái khả năng OCR trên máy, và luôn được chỉ ra những chỗ mờ/méo/mơ hồ để sửa hoặc thay nguồn — công cụ không bao giờ đoán hộ.
**Verified:** 2026-09-14T11:05:00Z
**Status:** passed
**Re-verification:** Yes — after UAT close of G-10-1 (commit a6bd4fd) and upgrade of truths 11 and 13 from PRESENT_BEHAVIOR_UNVERIFIED.

The prior report (verified 2026-09-14T10:30:03Z) is stale in substance, not only digest: frontmatter claimed `passed` / 17/17 / `behavior_unverified: 0` while the body left truths 11 and 13 PRESENT_BEHAVIOR_UNVERIFIED and Status human_needed. Two covered files changed afterwards (`src/kcs_core/culvert.py`, `tests/test_culvert_evidence.py` in a6bd4fd). This pass re-ran the checks. ROADMAP SC1–SC3 hold. UAT is complete (2/2, G-10-1 resolved). Judgment-tier must-NOTs stay listed (11 flagged, 2 confirmed this pass) — not a silent pass, not a new UAT queue.

10-05 PLAN backstop ("PDF-07/PDF-09 unclassified probe owned by 10-01..10-04") is a scoping constraint, not a product truth — not scored.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Engineer gets OCR label and grid proposals with locator to original image/page and can edit/approve; manual entry is a sourced correction, not extractor success (PDF-07, ROADMAP SC1) | ✓ VERIFIED | `propose_fields_ocr` / `propose_grid_ocr` write method=ocr into `culvert/proposals/` and `culvert/grids/`. `test_ocr_proposal_method_extractor_original`, `test_ocr_manual_edit_not_extractor_success`, `test_ocr_extract_approve_existing_gate`, `test_ocr_grid_extractor_original` passed this pass. MCP `culvert_ocr_propose` / `culvert_ocr_grid_propose` wrap the same ops. |
| 2 | Engineer sees OCR capability on the machine; missing component/language is a named scan-op error; vector-only still works; missing OCR is never a successful empty scan (PDF-08, ROADMAP SC2) | ✓ VERIFIED | Live `PYTHONUTF8=1 uv run kcs ocr --status`: engine pymupdf-bundled-tesseract, vie/eng true, missing [], smoke ok. `test_ocr_missing_names_component`, `test_ocr_guard_blocks_scan_ops`, `test_ocr_guard_leaves_vector_unblocked`, `test_ocr_empty_runtime_is_error_not_ok`, `test_ocr_grid_missing_runtime_is_error` in the 87-passed OCR+MCP run. |
| 3 | Engineer is shown blur/skew/mojibake/ambiguous number-unit/missing fields; the tool never guesses, fills 0, copies a neighbour, or silently promotes low-confidence values (PDF-09, ROADMAP SC3) | ✓ VERIFIED | Closed reasons on proposals (`pass1_pass2_differ`, `ocr_char_unclear`, `missing_unit`, `source_unclear`); `test_ocr_uncertainty_no_zero_no_neighbor` and `test_ocr_no_confidence_key` pass. Hole path leaves raw '' / value None (truth 13). No `confidence`/`probability` keys in OCR writers. CR-02/CR-03 remain warnings (detector quality, do not fill values). |
| 4 | `ocr_status` observes pymupdf version, tessdata dir, vie/eng presence, and a smoke OCR only when both language files exist; it never returns a stale 'not installed' note | ✓ VERIFIED | `ocrimg.ocr_status` rebuilds the dict every call (`ocrimg.py:125–149`). Live status matches `%LOCALAPPDATA%/kcs-tool/tessdata`. `test_ocr_status_observes_runtime` passed. |
| 5 | Scan/OCR ops never call urllib/httpx/requests or subprocess setx; install-support is a separate confirm op (PDF-08, D-09..D-11) | ✓ VERIFIED | `test_ocr_scan_op_no_install`, `test_ocr_setup_dry_run_no_network`, `test_ocr_no_setx`. `ocr_setup` remains the only `urlopen` site (`ocrimg.py:228`). |
| 6 | OCR label proposals reuse `run/culvert/proposals/{id}.json` with method ocr, extractor_original, locator.space unrotated_mediabox, locator.ocr chain, readings[] of observed passes only | ✓ VERIFIED | `test_ocr_proposal_method_extractor_original` passed this pass (`test_culvert_evidence.py:1495–1502`). |
| 7 | `propose_fields_ocr` runs exactly one light pass on a pixmap COPY (grayscale + gamma 1.5), records ops on readings pass 2, never loops or deskews | ✓ VERIFIED | `test_ocr_light_pass_once` asserts `ocr_region_words` called twice. `ocr_region_words(..., light=True)` calls `light_process_copy` once (`ocrimg.py:429–431`). Op layer defaults `light=True`. |
| 8 | No OCR artifact contains a confidence or probability key; disagreement/U+FFFD/missing-unit/empty become closed uncertainty strings, not a third guessed reading | ✓ VERIFIED | `test_ocr_no_confidence_key` passed this pass. Pass-2 joins `readings[]`; `extractor_original` stays pass-1. |
| 9 | Side-by-side run artifacts exist: original clip PNG, processed PNG, and a JSON listing applied ops; locators still point at the source page/hash via the ocr transform chain (D-03 files) | ✓ VERIFIED | `write_region_previews` writes `{rid}.original.pass1.png`, `{rid}.processed.pass2.png`, `{rid}.json` (`ocrimg.py:376–377`). First-success tests list those suffixes. |
| 10 | CLI/MCP OCR propose and grid envelopes list those D-03 clips on `artifacts[]` when `write_region_previews` ran — not proposal/grid JSON only (PLAN 10-02 key link; 10-05 gap closure) | ✓ VERIFIED | `ops.py:1656` / `1871` re-assign `previews = _ocr_region_artifacts(...)` after the producer. `test_ocr_side_by_side_artifacts` (no pre-call of `propose_fields_ocr`) and `test_ocr_grid_first_success_artifacts` passed. CLI/MCP wrappers return this envelope. |
| 11 | Vector words in a kept region that contain U+FFFD produce a switch proposal (method_from vector, method_to ocr) and a checkpoint asking `--ocr-propose`; inventory/propose_fields never auto-OCR (D-04) | ✓ VERIFIED | Was PRESENT_BEHAVIOR_UNVERIFIED. Containment at `culvert.py:485–488` now matches `propose_fields:203–206` (`Decimal(str(w[3])) <= Decimal(str(rect[3]))`, a6bd4fd). Write branch `culvert.py:515–521`. `test_ocr_d04_switch_asks_first` (`test_culvert_evidence.py:1640–1690`) uses `_cid_fffd_pdf`, asserts the word is U+FFFD and fully inside RECT, `needed is True`, `culvert/ocr/{rid}.switch.json` with method_from=vector / method_to=ocr / offending words kept, gate `culvert_ocr_switch`, action contains `--ocr-propose`, no method=ocr proposal. Named test passed this pass (red on pre-fix code per UAT). Verifier sentinel: `ocr_region_words`/`require_ocr` boom-patched; switch + `op_culvert_inventory` + `op_culvert_propose` → `ocr_calls=0`. |
| 12 | `propose_grid_ocr` from a kept region writes `grids/{region_id}.json` with method ocr, per-cell bbox/locator in unrotated_mediabox, title/unit nomination, extractor_original of ALL cells, always two-pass + previews; never `find_tables` on raster | ✓ VERIFIED | `test_ocr_grid_extractor_original` passed. `find_tables` only in vector `propose_grid` (`culvert.py:862`). `require_ocr` first (`culvert.py:1031`). |
| 13 | OCR grid holes stay raw '' / value null / status empty; no 0 / neighbour fill; >=90% mediabox grouping stays pending with a basis | ✓ VERIFIED | Was PRESENT_BEHAVIOR_UNVERIFIED. Production: hole branch `culvert.py:1134–1145` (`status_cell="empty"`, `issue="empty_cell"`, raw from empty join, `_decimal_str` → None); page-frame guard `culvert.py:1069–1073` / status `pending` if basis (`1173`). Named `test_ocr_grid_empty_stays_empty` still uses `_ocr_run`'s one word (no hole) — insufficient alone. Verifier spot-check this pass: two-band words A/B + C → 4 cells, 1 hole `raw=''` `value=None` `status=empty` `issue=empty_cell` `uncertainty=[]`; no `'0'` or neighbour copy; union bbox at 100% of 842×595 mediabox → `status=pending` with basis naming ">=90 percent of the page mediabox"; one small word → `status=proposed` / no basis. Matches UAT test 2 (12/12). |
| 14 | `group_issues` re-reads `grids/*.json` as well as xlsx and buckets raster causes without dropping xlsx groups; blocks_calc causes sort first | ✓ VERIFIED | `group_issues` None-path globs grids + method=ocr proposals (`culvert.py:2270–2290`). `test_ocr_group_issues_raster_causes` still in suite. Warning unchanged: OCR ops never call `group_issues`; `op_culvert_xlsx_read` still passes xlsx-only cells (`ops.py:2280`). |
| 15 | Inventory image records include placement bbox and transform from `get_image_info`; `image_table_read` stays false (PDF-07, PDF-02) | ✓ VERIFIED | `image_table_read = False` hardcoded (`culvert.py:1580, 1586`). `_image_meta` copies bbox/transform as Decimal strings (`culvert.py:1480–1485`). `test_ocr_inventory_image_bbox` still present. |
| 16 | `op_ocr_setup(confirm=False)` dry-run lists dest/official URLs/languages and does not network or write; `confirm=True` writes only vie/eng under the per-user dest, records ocr.json, re-runs ocr_status, never setx; success envelope is ocr_trial invite only (D-09..D-12) | ✓ VERIFIED | `test_ocr_setup_dry_run_no_network` passed. Live `kcs ocr --status` shows vie/eng + smoke ok from the 10-04 approved confirm. Do not re-run `--confirm`. `ocr_trial` checkpoint at `ops.py:1590–1592`. |
| 17 | Named-error envelopes still list only pre-existing `culvert/ocr/` files collected before the producer; success is never claimed by fabricating clip paths that `write_region_previews` did not write (10-05) | ✓ VERIFIED | Except branches assign the before-producer `previews` list (`ops.py:1635/1648–1652` and `1854/1862–1867`). `_ocr_region_artifacts` only returns `iterdir()` names with `{rid}.` prefix (`ops.py:1603–1608`). Named-error tests still do not assert `artifacts[]` (advisory WR-02). |

**Score:** 17/17 truths verified (0 present, behavior-unverified)

### Deferred Items

| # | Item | Addressed In | Evidence |
|---|------|-------------|----------|
| 1 | Live OCR quality / word-grouping on a real scanned BOQ (RESEARCH A4) | Phase 13 | EVAL-01/EVAL-02 hold-out scan accuracy; AGY-02 E2E. Phase 10 does not claim ≥95%/≥70%. |

Truths 11 and 13 are no longer deferred or human-queued — both branches were exercised this pass.

### Advisory (New Scope, Unevidenced)

New-scope findings from Step 7 with no deterministic evidence — reported, not blocking, do not revert closed must-haves.

| # | Finding | Category | Why Advisory |
|---|---------|----------|--------------|
| 1 | Error envelopes keep the pre-producer snapshot (WR-01) | architectural | 10-05 contract; missing-runtime artifacts=[] ; no failing test |
| 2 | Named-error tests never inspect `artifacts[]` (WR-02) | other | Ok-path first-success tests pin D-03 suffixes; error-path pin still missing in pytest |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/kcs_core/ocrimg.py` | OcrError, require_ocr, ocr_status, ocr_region_words, light_process_copy, ocr_setup, write_region_previews | ✓ VERIFIED | Clip-OCR via `pdfocr_tobytes` (`ocrimg.py:281`); no `get_textpage_ocr` call |
| `src/kcs_core/culvert.py` | propose_fields_ocr, propose_ocr_switch, propose_grid_ocr, group_issues raster, inventory bbox | ✓ VERIFIED | a6bd4fd: y1 containment in `propose_ocr_switch` matches `propose_fields`. `find_tables` not used on raster |
| `src/kcs_core/ops.py` | op_ocr_status, op_ocr_setup, op_culvert_ocr_propose, op_culvert_ocr_switch_propose, op_culvert_ocr_grid_propose | ✓ VERIFIED | Success path re-collects `_ocr_region_artifacts` after the producer (1656, 1871). Except branches keep the before-producer list |
| `src/kcs_cli/main.py` | `kcs ocr --status/--setup`, culvert `--ocr-propose/--ocr-switch/--ocr-grid` | ✓ VERIFIED | Exclusive `--status`/`--setup`; `--confirm` on setup |
| `src/kcs_mcp/server.py` | ocr_status, ocr_setup, culvert_ocr_propose, culvert_ocr_switch_propose, culvert_ocr_grid_propose | ✓ VERIFIED | Each wraps exactly one op (`server.py:636–689`, grid at 591–607) |
| `tests/test_ocr_runtime.py` | Wave 0 runtime + setup + mapping | ✓ VERIFIED | Collected in 87-passed OCR+MCP run |
| `tests/test_culvert_evidence.py` | OCR evidence names + first-success D-03 envelope tests + D-04 write-branch test | ✓ VERIFIED | `test_ocr_d04_switch_asks_first` now uses `_cid_fffd_pdf` and asserts the write. `test_ocr_grid_empty_stays_empty` still one-word (quality warning, not a missing artifact) |
| `pyproject.toml` | `requires_tessdata` marker | ✓ VERIFIED | Marker present; no new pip packages |

**Artifacts:** 8/8 exist, substantive, wired. `gsd_run query verify.artifacts` all five plans: all_passed.

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/kcs_mcp/server.py` | `src/kcs_core/ocrimg.py` | ocr_status tool → op_ocr_status → ocr_status; culvert_ocr_propose → propose_fields_ocr → ocr_region_words | ✓ WIRED | server.py 636–677 |
| `src/kcs_core/culvert.py` | `src/kcs_core/ocrimg.py` | propose_fields_ocr calls require_ocr then ocr_region_words; proposals/ store | ✓ WIRED | culvert.py:325–337 |
| `src/kcs_core/culvert.py` | `src/kcs_core/ocrimg.py` | propose_fields_ocr light pass via ocr_region_words(light=True) → light_process_copy; write_region_previews | ✓ WIRED | Files land under run/culvert/ocr/ |
| `src/kcs_core/ops.py` | `src/kcs_core/ocrimg.py` | op_culvert_ocr_propose success concatenates `_ocr_region_artifacts` AFTER propose_fields_ocr returns | ✓ WIRED | Re-collect at 1656. `test_ocr_side_by_side_artifacts` |
| `src/kcs_core/ops.py` | `src/kcs_core/culvert.py` | op_culvert_ocr_switch_propose → propose_ocr_switch | ✓ WIRED | ops.py:1700; needed from status=="proposed" (1705) |
| `src/kcs_core/ops.py` | `src/kcs_core/culvert.py` | op_culvert_ocr_grid_propose → propose_grid_ocr; success concatenates `_ocr_region_artifacts` AFTER the producer | ✓ WIRED | Re-collect at 1871. `test_ocr_grid_first_success_artifacts` |
| `src/kcs_core/culvert.py` | `src/kcs_core/ocrimg.py` | propose_grid_ocr require_ocr + two ocr_region_words + write_region_previews; no find_tables | ✓ WIRED | culvert.py:1031–1052 |
| `src/kcs_mcp/server.py` | `src/kcs_core/ocrimg.py` | ocr_setup tool → op_ocr_setup → ocr_setup; confirm default false | ✓ WIRED | server.py:647–658 |

**Wiring:** 8/8 connections hold. `gsd_run query verify.key-links` all five plans: all_verified (pattern check); named tests + disk/spot-checks are the real evidence for D-03 listing.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `ocr_status` | languages / missing / smoke | live tessdata files + optional pdfocr_tobytes | Yes (vie/eng present, smoke ok) | ✓ FLOWING |
| `propose_fields_ocr` | readings / raw / locator.ocr | `ocr_region_words` → pymupdf pdfocr_tobytes (or monkeypatch in unit tests) | Yes | ✓ FLOWING |
| `propose_grid_ocr` | cells[] | pass-1 word grouping, not find_tables | Yes — spot-check produced a real empty_cell hole | ✓ FLOWING |
| `propose_ocr_switch` | words[] / switch.json | vector `page.get_text("words")` containment | Yes — named test on Adobe-Identity Type0 U+FFFD | ✓ FLOWING |
| `write_region_previews` | pass1/pass2 PNG | `clip_light_pair` pixmap bytes | Yes | ✓ FLOWING |
| `op_culvert_ocr_propose` artifacts[] | preview paths | `_ocr_region_artifacts` AFTER producer | First-success lists existing D-03 files | ✓ FLOWING |
| `op_culvert_ocr_grid_propose` artifacts[] | preview paths | same re-collect | First-success lists existing D-03 files beside grids/{rid}.json | ✓ FLOWING |
| `ocr_setup` confirm | vie/eng traineddata | hardcoded tesseract-ocr/tessdata_fast URLs | Installed prior session; live status smoke ok | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| D-04 U+FFFD write branch (truth 11) | `PYTHONUTF8=1 uv run pytest tests/test_culvert_evidence.py::test_ocr_d04_switch_asks_first -q` | passed | ✓ PASS |
| D-04 inventory/propose_fields never OCR | in-process sentinel on `ocr_region_words`/`require_ocr` around switch + inventory + vector propose | `needed=True`, `ocr_calls=0` | ✓ PASS |
| OCR-grid hole + >=90% pending + small proposed (truth 13) | in-process `propose_grid_ocr` with two-band / full-mediabox / one-word monkeypatches | hole raw='' value=None status=empty issue=empty_cell; 100% → pending + PDF-05 basis; small → proposed | ✓ PASS |
| First-success field envelope | `...::test_ocr_side_by_side_artifacts -q` | passed | ✓ PASS |
| First-success grid envelope | `...::test_ocr_grid_first_success_artifacts -q` | passed | ✓ PASS |
| Named-error field/grid | `...::test_ocr_empty_runtime_is_error_not_ok` and `...::test_ocr_grid_missing_runtime_is_error` | passed | ✓ PASS |
| Live OCR diagnostic | `PYTHONUTF8=1 uv run kcs ocr --status` | status ok; vie/eng true; missing []; smoke ok | ✓ PASS |
| Regression named tests | proposal method, manual edit, no confidence, light pass, uncertainty, guard block/unblock, status observes, setup dry-run, no setx, scan-op no install | passed in the 17-name batch | ✓ PASS |
| Phase 10 modules | `PYTHONUTF8=1 uv run pytest tests/test_ocr_runtime.py tests/test_culvert_evidence.py tests/test_kcs_mcp.py -q` | 87 passed | ✓ PASS |
| `tests/golden/` | `git diff --stat -- tests/golden/` | empty | ✓ PASS |

Do not run `kcs ocr --setup --confirm` — tessdata is already installed; UAT forbids a re-run.

### Probe Execution

No `scripts/*/tests/probe-*.sh` and no phase-declared probe scripts. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| PDF-07 | 10-01, 10-02, 10-03, 10-05 | Local OCR label/grid proposals with locator; manual is an edit | ✓ SATISFIED | Producers + edit/approve tests + first-success D-03 envelope listing. CR-04 can still clobber two regions on one page (warning). |
| PDF-08 | 10-01, 10-03, 10-04 | Live OCR capability; missing component named; vector-only lives | ✓ SATISFIED | Live status + named-error tests + setup dry-run. REQUIREMENTS.md still says "Gaps Found" for PDF-08 — stale process state from the prior `gaps_found` verification, not a code gap. |
| PDF-09 | 10-02, 10-03, 10-05 | Show unclear places; never guess/fill 0/neighbour | ✓ SATISFIED | Uncertainty reasons + no-confidence tests + hole/90% spot-check. CR-02/CR-03 degrade detector quality (warnings). |
| PDF-02 | 10-03 (cross-ref; Phase 09 owner) | Inventory classes; text page never a read image table | ✓ SATISFIED | `image_table_read` stays False; bbox/transform added. |
| PDF-05 | 10-03 (cross-ref; Phase 09 owner) | Grid row–col–title–unit; unclear/title-block stays pending | ✓ SATISFIED | Vector grid unchanged; OCR reuses >=90% pending guard — now exercised by verifier spot-check. |

No orphaned Phase 10 IDs. REQUIREMENTS.md maps PDF-07/08/09 to Phase 10.

### Decision Coverage

All 12 trackable CONTEXT.md decisions (D-01..D-12) are honored by shipped artifacts (`gsd_run query check.decision-coverage-verify`: honored 12 / total 12). Non-blocking. D-04 write branch is now on a named test, not only on disk code.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_ocr_runtime.py | PDF-08 | 10 | 0 (`requires_tessdata` is host-conditional; tessdata is present here) | no | value / behavioral | OK |
| tests/test_culvert_evidence.py OCR names | PDF-07/09 | 15 named | 0 | no | mixed | 1 weak (see below) |
| tests/test_kcs_mcp.py parity/typed | PDF-07/08 | 4 named | 0 | no | value (envelope equality) | OK |

**Disabled tests on requirements:** 0
**Circular patterns detected:** 0
**Insufficient assertions:** 1 → WARNING (`test_ocr_grid_empty_stays_empty` still one word / no hole; truth 13 is proven by the verifier spot-check and UAT test 2, not by that name)

- `test_ocr_d04_switch_asks_first` is no longer weak — `_cid_fffd_pdf` + write-branch asserts (a6bd4fd)
- `test_ocr_group_issues_raster_causes` only asserts `ocr_uncertain`
- `test_ocr_side_by_side_artifacts` still has a dead `assert any("processed" in a)` after the processed.pass2.png suffix assert (10-REVIEW IN-01, info)

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/kcs_core/ops.py | 1635, 1854 | Before-producer `_ocr_region_artifacts` kept on except branches | 📋 Advisory | 10-05 contract. WR-01: a failure after `write_region_previews` omits on-disk clips. Not a carried-forward gap; no failing test. |
| tests/test_culvert_evidence.py | named-error tests | Named-error tests ignore `artifacts[]` | 📋 Advisory | WR-02. |
| src/kcs_core/culvert.py | 54 then 785 | `_UNIT_TOKENS` rebound to BOQ count-unit tuple | ⚠️ Warning | CR-02. Unchanged by a6bd4fd (2-line y1 fix only). Does not fill 0. |
| src/kcs_core/culvert.py | 1107–1130 | `column_alignment` from word-count vs title length after hole padding | ⚠️ Warning | CR-03. Over-flags, does not guess. |
| src/kcs_core/culvert.py | 367–368 | evidence_id `{sha8}-p{page}-ocr{n}` | ⚠️ Warning | CR-04 two-region clobber. Grids use region_id. |
| src/kcs_core/ops.py | 1611–1681, 1837–1892 | OCR ops never call `group_issues` | ⚠️ Warning | Raster causes stay on proposal/grid JSON until something else regroups |
| src/kcs_core/ops.py | ~2280 | `group_issues(run_dir, read["cells"])` xlsx-only replace | ⚠️ Warning | Later xlsx read can drop raster groups |
| tests/test_culvert_evidence.py | 1799 | Dead `assert any("processed" in a)` | ℹ️ Info | IN-01; does not hide a miss — the three suffix asserts sit above it |

No TBD/FIXME/XXX debt markers in phase-modified production files. `tests/golden/` untouched.

### 10-REVIEW.md weighing (incremental 10-05, still current)

| ID | Makes a ROADMAP SC untrue? | Disposition |
| -- | --- | --- |
| Prior CR-01 first-success artifacts[] | Closed on ok path | ✓ gap closed (truth 10) |
| WR-01 error-path pre-producer snapshot | No — specified 10-05 behavior; missing-runtime is [] | 📋 Advisory |
| WR-02 named-error tests skip artifacts[] | No — ok-path tests pin D-03 suffixes | 📋 Advisory |
| IN-01 dead assert | No | ℹ️ Info |
| CR-02 / CR-03 / CR-04 | Unchanged by a6bd4fd | ⚠️ Warning (carried) |

### Human Verification Required

None. UAT (`10-UAT.md`) is `status: complete`, 2/2 passed, 0 issues. G-10-1 resolved by a6bd4fd. Harvested 10-04 `<human-check>` (permit tessdata_fast download) is already done on this machine: `kcs ocr --status` reports vie/eng with smoke ok. Do not re-run `--confirm`.

Real-scan BOQ quality is deferred to Phase 13 EVAL/AGY-02.

Judgment-tier prohibitions remain in `unverified_prohibitions` (11 flagged, 2 confirmed this pass). They are not re-queued as human_verification items after UAT complete.

### Gaps Summary

None blocking. Prior truth 10 / D-03 envelope listing stays closed. Truths 11 and 13 are now VERIFIED with named-test / spot-check evidence on the write and empty-cell / page-frame branches. G-10-1 (inverted y1) is fixed. `covered_digest` recomputed after a6bd4fd + 10-UAT.md.

### Fingerprint re-stamp (orchestrator, 2026-09-14)

`covered_digest` was re-stamped after `gsd_run query phase.complete 10` rewrote two declared covered files — `.planning/ROADMAP.md` (progress row → Complete) and `.planning/REQUIREMENTS.md` (PDF-08 → `[x]`/Complete). No file under `src/` or `tests/` changed between verification and the re-stamp, so every finding above still holds; the re-stamp only re-anchors the byte fingerprint to the settled tracking files. Declaring those two files as covered inputs is circular — `phase.complete` is their single writer and runs after verification — so this phase reads `stale` again on any later edit to them, or on a checkout that materializes different line endings (the digest hashes raw bytes and does not normalize EOL). Phases 08 and 09 have the same condition.

---

_Verified: 2026-09-14T11:05:00Z_
_Fingerprint re-stamped: 2026-09-14 (post-completion)_
_Verifier: Claude (gsd-verifier)_
