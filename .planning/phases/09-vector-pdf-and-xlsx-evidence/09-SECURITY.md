---
phase: "09"
slug: "vector-pdf-and-xlsx-evidence"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-10"
---

# Phase 9 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Source documents (PDF/XLSX) → run/ | Source PDFs and XLSX workbooks are opened read-only under `require_recorded_source` / `require_run_artifact`; outputs go only to `run/culvert/*` | Evidence tokens, hashes, proposals (no mutation of sources) |
| Agent vs human confirmations | Every approve/confirm path gates on `_official_reviewer_error` + `human_evidence` splat (agent_param/human_confirmed default false) | Provenance flags, decision records |
| Audit key namespace | `culvert:extract|operand|scope|convention:{id}` distinct from `areas:confirm` to prevent privilege fall-through | Decision classification |
| External workbook links | Never updated on open; unresolved sheets become `external_ref_unverified`, not silent numbers | Per-cell issues |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-09-01 | Repudiation | extract/operand/scope/convention approve | high | mitigate | `_official_reviewer_error` reviewer gate + `human_evidence` splat; edit ≠ approve; pending grids refuse approve (`test_map05_agent_param_not_human_confirmed`, `test_map05_reviewer_human_refused`, `test_pdf04_locked_run_refuses_propose`, `test_pdf06_convention_required_before_operand_approve`) | closed |
| T-09-02 | Tampering | source PDF/XLSX opens | high | mitigate | `require_recorded_source` + `require_run_artifact` on every open/write; locked run refuses culvert ops; sources never saved (`test_ing07_tamper_locks_and_culvert_op_refuses`, `test_ing08_locked_run_refuses_xlsx_read`) | closed |
| T-09-03 | Spoofing | scope/role identity from filename | high | mitigate | confirmed starts false; filename and 0-19 defaults forbidden; roles from headers only (`test_pdf03_filename_is_not_confirmed_scope`, `test_ing08_roles_not_from_filename`) | closed |
| T-09-04 | Information disclosure | op_culvert_* envelopes | medium | mitigate | CulvertError.errors name item + next action; no traceback in envelope (`_error_envelope`) | closed |
| T-09-05 | Tampering | page classify / derotation / cell records | high | mitigate | text page never reports image-table read; mixed/scan set ocr_needed; caller rects always derotated with space+rotation persisted; per-cell issues, no fail-all, no fill-with-zero, no COM recalc (`test_pdf02_*`, `test_pdf04_derotated_rect_contains_words`, `test_ing08_*`) | closed |
| T-09-06 | Tampering | region_id path writes | medium | mitigate | `require_run_artifact` + section-name charset validation before any write under `regions/` | closed |
| T-09-07 | Elevation | audit._decision_key fall-through | high | mitigate | `culvert:extract/operand/scope/convention` keys registered before `areas:confirm`; both convention+operand gates effective in classify_decisions (`test_map06_culvert_token_not_areas_confirm`) | closed |
| T-09-08 | Tampering | external links | medium | mitigate | links not updated on open; unresolved sheet → `external_ref_unverified` issue, not a number | closed |
| T-09-09 | Tampering | eval artifacts | medium | mitigate | `accuracy_not_demonstrated` required in HOLD-OUT-PLAN (4 occurrences); KM122 reference not golden; no expected C30 totals in eval docs | closed |
| T-09-SC | Tampering | package installs | high | accept | No new packages this phase — pymupdf/openpyxl already human-approved | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| T-09-SC | T-09-SC | No new packages added in phase 09; all parsing/geometry libraries (pymupdf, openpyxl, shapely, ezdxf) were human-approved in earlier phases and pinned in `pyproject.toml` | Plan threat models (all 7 plans) | 2026-09-10 |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-10 | 10 | 10 | 0 | gsd-secure-phase (orchestrator, L1 grep verification) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-10