---
phase: "05"
slug: "kcs-dossier-export"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-04"
---

# Phase 05 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| sample/golden XLSM → core | Untrusted macro workbooks inspected read-only (zipfile/openpyxl), never saved; COM only ever opens a staging copy | cached cells, VBA parts |
| templates_root / CLI paths → select_template | User-supplied paths classify- and fingerprint-gated with no override | file paths |
| run-tree JSON → projection/checking | remaining.json / remaining_volume.json / previews are the only numeric inputs; never recomputed | persisted Decimals |
| Excel COM host → core | Excel is an external process; com_error is wrapped, never crosses raw | cell read-backs |
| staged artifacts → promotion | DIAGNOSTIC-staged copies until sha re-verification + content-bound approval tokens pass | XLSM/PDF bytes |
| CLI output paths → filesystem | Must stay under run_dir, never hit a recorded source, never overwrite an existing accepted file | paths |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-01 | Tampering | source/sample XLSM + output paths | high | mitigate | Read-only zipfile/openpyxl (never save); `shutil.copy2` to staging; `assert_dossier_writable` path guards (`is_relative_to(run_dir)`, recorded-source inequality, `.xlsm` suffix); checking refuses existing path and `.xlsm`; unique DIAGNOSTIC / while-exists stems | closed |
| T-05-02 | Tampering | untrusted macro template | high | mitigate | `classify_template` (Dap nen K95 / Dap K98 folders only) + `validate_fingerprint` + capacity gate, no override (`template_map.py:460,509-512`); fixtures record `has_vba`/`package_parts` only, no macro execution | closed |
| T-05-03 | Tampering | output path traversal | high | mitigate | Output under `run_dir`, never a recorded source (lift.py T-04-01/02 pattern), PDF path under `run_dir/dossier` | closed |
| T-05-04 | Tampering | silent external-link update | high | mitigate | `Workbooks.Open(UpdateLinks=0)` at all three COM entry points + `DisplayAlerts=False` (`office.py`) | closed |
| T-05-05 | Spoofing | stale tokens / unverified cells shipped / DRAFT mistaken as accepted | high | mitigate | cell_diff non-empty raises + DIAGNOSTIC prefix; `token_valid` against current manifest / pdf sha256 before export and promote; DRAFT title + withheld totals | closed |
| T-05-06-01 | Tampering | openpyxl bounds read on real samples | high | mitigate | Bounds fix changes only which cells are READ; inspection stays load-without-save | closed |
| T-05-06-02 | Tampering | untrusted explicit template path | high | mitigate | Explicit paths pass the full classify + fingerprint + capacity gate; `expected` param only selects which map validates | closed |
| T-05-06-03 | Spoofing | synthetic expected dict replacing committed fixture | medium | mitigate | `expected` defaults None at production call sites; gate still runs against whatever map is selected | closed |
| T-05-07-01 | Tampering | source template during live fill | high | mitigate | Byte-copy + COM on the staging copy; live sha256-equality assertion — verified live in UAT auto-test (sha unchanged through fill, PDF, promote) | closed |
| T-05-07-02 | Tampering | unverified cells shipped in official XLSM | high | mitigate | Read-back diff over every written writable cell + every mapped derived ref; data-beyond-mapped refuses before COM | closed |
| T-05-07-03 | Spoofing | invented identity values on the cover sheet | medium | mitigate | Identity lookup grounded per cell, no fallback; ungrounded cell raises (D-02) | closed |
| T-05-07-04 | Tampering | locale-dependent coercion through COM | medium | mitigate | All numeric writes pass through `_num` as floats; no Decimal strings cross COM | closed |
| T-05-08-01 | Tampering | staged XLSM modified between export and promote (TOCTOU) | high | mitigate | `staged_xlsm_sha256` recorded at export; `promote_pair` recomputes and refuses on mismatch | closed |
| T-05-08-02 | Repudiation | promotion without approval trail | medium | mitigate | Approvals ledger records both promoted sha256s; content-bound range token binds the promoted destination | closed |
| T-05-08-03 | Tampering | missing/malformed evidence read as clean | high | mitigate | Explicit `DossierError` on absent or non-dict cell_diff.json; no `or {}` default on the diff load | closed |
| T-05-08-04 | Denial of Service | COM failure surfaces as raw traceback | low | mitigate | `com_error` wrapped into one named `RuntimeError` at all three COM entry points | closed |
| T-05-09-01 | Elevation of Privilege (logic) | unclassified section passing the export gate | high | mitigate | `TERMINAL_SECTION_STATUSES = {"approved"}` — unknown status blocks (dossier.py:63) | closed |
| T-05-09-02 | Tampering | wrong volume series via first-series fallback | high | mitigate | Both interval consumers refuse on the missing `remaining_after_current` alias (I8) | closed |
| T-05-09-03 | Repudiation | approval ledger truncated by crash mid-write | medium | mitigate | `_write_json_atomic` (temp + `os.replace`) on ledger and all dossier evidence files | closed |
| T-05-09-04 | Tampering | page-count gate miscounting | medium | mitigate | Both counters count the same physical pages; live agreement test (`test_page_count_agreement`) | closed |
| T-05-09-05 | Denial of Service | Excel spawned by test collection | low | mitigate | Per-test lazy availability probe, never at collection | closed |
| T-05-10-01 | Tampering | official band wider than requested range | high | mitigate | `_official_station_rows` closed-interval clip + empty/endpoint/refusal validations (CR-01); verified live: band exactly [start,end], row after band cleared | closed |
| T-05-10-02 | Tampering | unparseable --start/--end blanking identity cells | high | mitigate | `DossierError` before any `ClearContents` (WR-01) | closed |
| T-05-10-03 | Information Disclosure | null station / null cell_diff traceback | medium | mitigate | or-empty-dict station access; `isinstance(diff, dict)` check (WR-02) | closed |
| T-05-10-04 | Tampering | stations beyond derived cells written unchecked | medium | mitigate | Refuse when filtered count exceeds derived `per_station_area` cells | closed |
| T-05-SC | Tampering | package installs | low | accept | No new packages after 05-01; pywin32 312 legitimacy audited in RESEARCH (Package Legitimacy Audit verdict OK) | accepted |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| ACC-05-SC | T-05-SC (all plans) | No new packages after pywin32 312 (legitimacy-audited in RESEARCH); each plan's SC row is "accept" | gsd-secure-phase (auto) | 2026-09-04 |
| ACC-05-D07 | T-05-02 / T-05-07-02 | D-07 `--template` explicit path: unmapped KL/PYC/DATA/KT regions keep donor sample data (05-REVIEW WR-02, deferred in 05-10 WR-03); exact-match golden path unaffected, lifts never enter the official XLSM | 05-10 plan (documented deferral) | 2026-09-04 |
| ACC-05-WR04 | T-05-05 | A failed `--pdf` leaves the staged PDF on disk and `--approve-pdf` picks newest by mtime (05-REVIEW WR-01, deferred 05-10 WR-04); happy path fully gated, promotion re-verifies XLSM sha | 05-10 plan (documented deferral) | 2026-09-04 |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-04 | 27 | 25 | 0 | Claude (gsd-secure-phase, ASVS L1 grep + live UAT evidence) |

Evidence: L1 grep verification of every mitigation pattern in `src/kcs_core/{dossier,office,template_map}.py` + `pyproject.toml`, plus the live UAT auto-test run (`uat_auto_report.json`, 70/70 pass) which exercised sha preservation through the full promote chain, the dirty-fill DIAGNOSTIC refusal, token gates, and the page-count agreement (8 == 8) on both K95 and K98 arms.

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-04