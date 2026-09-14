---
phase: "10"
slug: "clear-scan-ocr-and-uncertainty"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-14"
---

# Phase 10 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> Register authored at plan time (`register_authored_at_plan_time: true` — all five
> 10-0N-PLAN.md carried a parseable `<threat_model>` block). Verified at L1
> (grep + named-test depth), which is sufficient at `asvs_level: 1`.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Machine tessdata files → `require_ocr` | Missing/corrupt data must not look like a successful extract | Traineddata presence; runtime version |
| Kept-region clip pixmap → proposal JSON | OCR text is untrusted until extract-approve; the locator must point at the source page, not the pixmap | OCR word text + bbox |
| Scan op → network / installer | A read-scan command must not download or `setx` | None (must stay zero) |
| Agent reviewer string → extract token | Unchanged Phase 09 gate; OCR adds no second approve path | Approval token |
| Pass-2 processed pixmap → readings | Processed pixels are not source coords; the user must see original beside processed | Processed pixmap + ops sidecar |
| Vector U+FFFD → OCR | Auto-fallback would hide an encoding failure and relabel OCR as vector | Replacement chars (0xFFFD) |
| Uncertainty reason → approve | A disagreement is not a license to self-approve or fill holes | Closed reason codes |
| OCR words → grid cells | Wrong grouping could mint quantities; pending + `edit_grid` + empty-hole rule contain it | Grid cells |
| Grid JSON → `extract_approve` | `extractor_original` must survive edits so EVAL can score the extractor, not the human | Grid snapshot |
| Image info bbox → locator chain | Missing placement would make processed-image coords look like source coords | `get_image_info` bbox/transform |
| GitHub `tessdata_fast` → local traineddata | Supply chain: only official org URLs, recorded sha256, smoke via `ocr_status` | Two public `.traineddata` files |
| `confirm` flag → network | Default false; scan ops cannot reach this function | Boolean permission flag |
| Per-user dest → machine config | No `setx` / no admin; an unwritable dest stops | Per-user tessdata dir |
| Producer write → ops envelope `artifacts[]` | Untrusted/AGY clients only see clips if listed; disk files without envelope entries are invisible on the checking sheet | Artifact path list |
| Processed clip PNG → engineer judgment | D-03 requires original beside processed so light-pass changes are visible | Clip PNG pair |
| Error envelope → caller | Missing tessdata must stay a named error; do not advertise a successful checking sheet when `write_region_previews` did not run | Error envelope |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-10-01 | Spoofing | `ocr_status` / `require_ocr` | high | mitigate | Live file/smoke observation every call (`ocrimg.py:92` `require_ocr`, `:125` `ocr_status` names missing langs in errors and reports pymupdf version + resolved tessdata dir). Tests: `test_ocr_missing_names_component`, `test_ocr_status_observes_runtime`, `test_ocr_guard_blocks_scan_ops`, `test_ocr_guard_leaves_vector_unblocked` | closed |
| T-10-02 | Tampering | `op_culvert_ocr_propose` | high | mitigate | Scan ops never `urllib`/`subprocess`/`setx`: the only `urllib` use is inside `ocrimg.ocr_setup` (`ocrimg.py:228`, 10-04 confirm path); scan ops (`ops.py:1612`, `ops.py:1848`) never reach it. Tests: `test_ocr_scan_op_no_install`, `test_ocr_no_setx` | closed |
| T-10-03 | Tampering | `ocr_region_words` locator | high | mitigate | Transform chain recorded into `locator.ocr` (`culvert.py:378`, `:1175`); `ocr_region_words` returns unrotated-mediabox space with no derotation matrix (`ocrimg.py:405`, `:443`). Test: `test_ocr_mapping_unrotated_rotation270` | closed |
| T-10-04 | Repudiation | `propose_fields_ocr` / `extract_approve` | high | mitigate | `extractor_original` pass-1 snapshot on fields (`culvert.py:415`) and deepcopy of ALL grid cells/title_row/unit_row before write (`culvert.py:1178`); approve rides the existing `culvert_extract` reviewer gate (`ops.py:1673`); edits do not rewrite the original. Tests: `test_ocr_proposal_method_extractor_original`, `test_ocr_manual_edit_not_extractor_success`, `test_ocr_extract_approve_existing_gate`, `test_ocr_grid_extractor_original` | closed |
| T-10-05 | Tampering | `uncertainty` / `propose_fields_ocr` holes | high | mitigate | Closed reason list `_UNCERTAINTY_REASONS` (`culvert.py:48`); empty stays empty — grid holes written as explicit empty cells with `issue: empty_cell` (`culvert.py:1143`, `:1157`); no confidence key anywhere. Tests: `test_ocr_uncertainty_no_zero_no_neighbor`, `test_ocr_no_confidence_key`, `test_ocr_grid_empty_stays_empty`, `test_pdf05_unclear_grid_stays_pending` | closed |
| T-10-06 | Elevation of privilege | `grid_id` path | high | mitigate | `_grid_json_path` (`culvert.py:751`) refuses traversal-shaped ids via `pdfimg._valid_section_name` then `require_run_artifact` before any path is built (same shape as the Phase 09 `_region_json_path`). Tests: `test_cr01_evidence_id_traversal_refused`, `test_geometry_approve_refuses_traversal_section` | closed |
| T-10-07 | Tampering | source PDF / PNG sidecar writes | high | mitigate | `require_recorded_source` (`pdfimg.py:74`) + `require_run_artifact` (`pdfimg.py:58`) guard every reader/writer; `write_region_previews` writes only `run/culvert/ocr/{rid}.*` (`ocrimg.py:376-383`); no `doc.save` exists in `ocrimg.py` and pixmap/OCR PDFs are memory or run artifacts. Test: `test_unrecorded_source_refused` | closed |
| T-10-08 | Tampering | `ocr_setup` confirm | high | mitigate | Only official `tesseract-ocr/tessdata_fast` org URLs (`ocrimg.py:159-169`, derived from `TESSDATA_FAST_SOURCE`), `sha256_file` recorded per file (`ocrimg.py:249`), `url`/`tag`/`size`/`sha256` persisted to `ocr.json` (`ocrimg.py:259`); the `ocr_setup` checkpoint shows the URLs before any fetch (`ops.py:1580`), dry-run makes no network call. Tests: `test_ocr_setup_dry_run_no_network`, `test_ocr_setup_confirm_mocked` | closed |
| T-10-09 | Information Disclosure | OCR executor / `urllib` | high | mitigate | In-process pymupdf only (`_ENGINE = "pymupdf-bundled-tesseract"`, `ocrimg.py:59`); no cloud OCR SDK or `requests`/API-key path exists in the module; the sole outbound request is a GET of the two public traineddata files — no drawing or dossier bytes leave the machine | closed |
| T-10-11 | Elevation of privilege | dest permissions | high | mitigate | `_d11_stop` (`ocrimg.py`) raises a named error, and a write probe (`dest/.kcs-write-probe`) runs before any fetch — the function stops, never retries elsewhere, never elevates, no machine-wide fallback. Test: `test_ocr_setup_unwritable_dest_stops` | closed |
| T-10-D04 | Elevation of privilege | `propose_ocr_switch` | high | mitigate | `propose_ocr_switch` (`culvert.py:449`) never calls `ocr_region_words`, never calls `write_approvals` and never rewrites the source; it returns an ask-only checkpoint pointing at `kcs culvert --ocr-propose`. Test: `test_ocr_d04_switch_asks_first` | closed |
| T-10-G01 | Tampering | `op_culvert_ocr_propose` / `op_culvert_ocr_grid_propose` `artifacts[]` | high | mitigate | Fresh `_ocr_region_artifacts` re-collect AFTER a successful producer (`ops.py:1656`, `ops.py:1871`) so the first ok envelope lists the D-03 pass1/pass2 pair and the ops sidecar. Tests: `test_ocr_side_by_side_artifacts`, `test_ocr_grid_first_success_artifacts` | closed |
| T-10-G02 | Information Disclosure | first-success OCR envelope | medium | mitigate | The prefix scan lists `{rid}.original.pass1.png` beside `{rid}.processed.pass2.png` and the `{rid}.json` sidecar (`ocrimg.py:376-377`); proposal/grid JSON is never returned as if the checking sheet were present — no confidence field exists to imply one | closed |
| T-10-G03 | Repudiation | error-path `artifacts[]` | medium | mitigate | The before-producer `previews` assignment is used on the `except` branches only (`ops.py:1639`/`1653`, `ops.py:1866`/`1878`); the ok path reassigns before building the envelope. No clip path is fabricated and no `ok` is returned when previews were not written. Tests: `test_ocr_empty_runtime_is_error_not_ok`, `test_ocr_grid_missing_runtime_is_error` | closed |
| T-10-SC | Tampering | package installs | high | accept | No new pip packages this phase — `pyproject.toml` and `uv.lock` are untouched across the phase-10 commit range. No host Tesseract installer either (see Accepted Risks Log) | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|-----------|-----------|-------------|------|
| AR-10-01 | T-10-SC | Zero new pip packages this phase, and no host Tesseract installer: the engine is the Tesseract build already bundled in the pymupdf wheel. The only new bytes ever fetched are two public `.traineddata` files from the official `tesseract-ocr` GitHub org, and only after explicit `confirm` (T-10-08/T-10-09 mitigate the fetch itself). Residual supply-chain exposure is therefore limited to that already-installed wheel plus an opt-in, checksum-recorded, two-file download — accepted rather than mitigated because vendoring or pinning traineddata would exceed v1 scope. | phase-10 secure-phase audit | 2026-09-14 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-14 | 15 | 15 | 0 | gsd-secure-phase (State B — created from PLAN threat models + SUMMARY flags) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-14
