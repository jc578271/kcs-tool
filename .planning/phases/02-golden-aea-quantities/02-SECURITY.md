---
phase: 02
slug: golden-aea-quantities
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: 2026-08-29
---

# Phase 02 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Operator CSV/XLSX → ingest_tabular | Untrusted tabulated rows; missing fields, empty stations, and spelling variants of the same chainage cross here | station strings, area Decimals |
| kcs_core → source file | Read-only; never save | source bytes (read) |
| kcs_core → run directory | Sole write domain for tabular.json | tabular.json |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-02-01 | Tampering | ingest_tabular CSV/XLSX cells | high | mitigate | Decimal parse; blank/non-numeric is IngestError not zero (D-11); tests in test_tabular.py | closed |
| T-02-02 | Tampering | compute_aea start/end | high | mitigate | Require start.metres < end.metres; no auto-swap (D-08); VolumeError tests | closed |
| T-02-03 | Tampering | source CSV/XLSX drift | high | mitigate | verify_sources before open; locked run refuses ingest | closed |
| T-02-04 | Tampering | silent rounding of pay quantities | high | mitigate | GoldenProfile.round_report only at report totals; full-precision interval sum; exact displayed 73484.24 | closed |
| T-02-05 | Tampering | blank coerced to zero | high | mitigate | Numeric 0 valid; blank is error listing station/alias (D-11) | closed |
| T-02-06 | Tampering | _read_csv short rows | high | mitigate | _field() treats out-of-range CSV index as blank; reuses IngestError blank/unparseable paths (D-04, CR-01) | closed |
| T-02-07 | Tampering | _read_xlsx empty station | high | mitigate | Skip only rows whose mapped station and area cells are all empty; missing station plus filled area is IngestError, write_tabular not called (D-04, CR-02) | closed |
| T-02-08 | Tampering | _coalesce identity split | high | mitigate | Group on Station.metres Decimal equality so trailing-zero spellings cannot hide a conflict or pick the wrong AEA bound (D-04, CR-03) | closed |
| T-02-SC | Tampering | package installs | high | mitigate | No new runtime packages beyond pinned openpyxl>=3.1.5,<4; stdlib csv only | closed |

*Status: open · closed · open — below {block_on} threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-08-29 | 9 | 9 | 0 | gsd-security-auditor (L1 grep-depth, ASVS 1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-08-29
