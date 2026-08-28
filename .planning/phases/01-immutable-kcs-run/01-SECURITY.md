---
phase: 01
slug: immutable-kcs-run
status: secured
threats_open: 0
asvs_level: 1
created: 2026-08-28
---

# Phase 01 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Operator CLI → kcs_core | Untrusted paths, station strings, `--label`, `--resolve-station` enter here | path strings, station text, label text |
| kcs_core → source files | Read-only legal artifacts; must never be written | source bytes (DWG/XLSM/PDF/XLSX/CSV) |
| kcs_core → `./runs/` | Sole write domain for this phase | run dir + run.json manifest |
| verify_sources → run.json | Lock write is the only allowed mutation of an existing run | status / lock fields |
| Manifest JSON → later phases | run.json is trusted input for Phases 2–6 | station identity, source fingerprints |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-1-01 (01-01) | Tampering | src/kcs_core/run.py source open / start_run | high | mitigate | `open(..., "rb")` is the only `open()` in `src/`; writes only `cwd/"runs"` mkdir + run.json; `test_sources_byte_identical_after_start` | closed |
| T-1-02 (01-01) | Tampering | unique_run_dir / --label | high | mitigate | `slugify` strips `/` `\` so label cannot escape `runs/`; slug is one path component under `cwd/"runs"` | closed |
| T-1-03 (01-01) | Tampering | station.py parse_station / start_run | high | mitigate | Discriminated Station/Ambiguous/NamedPeg/Unparseable; start_run only appends Station, else `unresolved station`; no silent metres | closed |
| T-1-04 (01-01) | Spoofing | path strings in run.json | medium | mitigate | Opaque OS-path I/O (normcase/abspath); original Unicode stored verbatim via `ensure_ascii=False`; no NFC in src | closed |
| T-1-SC (01-01) | Tampering | package installs (pytest/ruff) | high | mitigate | Package Legitimacy Audit in 01-RESEARCH.md; `dependencies = []`; lock pytest 9.1.1 / ruff 0.16.5; no extra runtime packages | closed |
| T-1-01 (01-02) | Tampering | verify_sources | high | mitigate | Lock on digest mismatch; mutates only status/lock, never `sources[].sha256` (D-14); test asserts recorded digest unchanged | closed |
| T-1-02 (01-02) | Tampering | start_run source list | high | mitigate | Extension allowlist `{dwg,xlsm,pdf,xlsx,csv}`; collect-all failure raises before any run-dir mkdir (D-07); tests for disallowed + empty sources | closed |
| T-1-03 (01-02) | Tampering | --resolve-station | high | mitigate | Chosen metres must match an Ambiguous interpretation or explicit NamedPeg value; no default pick (D-10, D-11) | closed |
| T-1-04 (01-02) | Spoofing | Vietnamese paths / NFC | medium | mitigate | Dedup key is OS-path (normcase/abspath), not NFC; `ensure_ascii=False` on start and lock write; Vietnamese round-trip test | closed |
| T-1-SC (01-02) | Tampering | package installs | high | mitigate | No new packages in 01-02; still zero runtime deps; tech-stack.added empty | closed |

*Status: open · closed · open — below {block_on} threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on (high) count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-08-28 | 10 | 10 | 0 | gsd-security-auditor (ASVS L1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate)
- [x] Accepted risks documented in Accepted Risks Log (none)
- [x] `threats_open: 0` confirmed
