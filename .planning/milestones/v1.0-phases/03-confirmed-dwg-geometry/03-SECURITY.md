---
phase: 03
slug: confirmed-dwg-geometry
status: verified
threats_open: 0
asvs_level: 1
created: 2026-09-01
---

# Phase 03 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Operator / AutoCAD MCP → source DWG | Untrusted host; must not in-place-save the legal drawing | DWG bytes (read-only) |
| Operator CLI → kcs_core | Paths, region, summary JSON enter here | paths, region bbox, summary JSON |
| kcs_core → working DXF | Derived file under the run; not a source of truth for hash-guard | DXF geometry |
| kcs_core → recorded DWG | Read-only legal source; hash-guarded by verify_sources | sha256 digest |
| Confirmation summary → areas.json | Only a matching approval token licenses compute | summary hash, approval token |
| Repair proposal → confirmed linework | Tool-invented coordinates become m² if applied without review | proposal coords |
| profile.json / cad_meta.json → areas.json | Units and profile version become quantity provenance | insunits, gap_tolerance, units |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-03-01 | Tampering | parse_dxf / HOST_SEQUENCE | high | mitigate | Never parse DWG; working DXF is a new work/ file; verify_sources before parse; refuse `.dwg` before ezdxf.readfile (cad.py:113) | closed |
| T-03-02 | Tampering | propose_candidates / confirm_section | high | mitigate | Profile proposes only; compute requires summary_hash match; low-confidence never auto-confirms (D-04, D-05, D-02) | closed |
| T-03-03 | Tampering | parse_dxf header | high | mitigate | Read `$INSUNITS` from doc.header; persist insunits on areas.json; tracer fixture locks 6 (cad.py:117) | closed |
| T-03-04 | Tampering | compute_section_areas validity gate | high | mitigate | is_valid / is_valid_reason; invalid goes to exceptions, not total; no rewrite-to-valid (D-16) | closed |
| T-03-05 | Tampering | tracer closures / apply_repair | high | mitigate | Closures are confirmed LINE handles, not auto-joined endpoints; apply_repair mutates only proposal endpoints or inserts proposed segment (D-08, D-14) | closed |
| T-03-06 | Tampering | confirm_section / compute ownership | high | mitigate | Entities outside --region not attached; confirm refuses blocked; compute refuses a handle on two summaries; dual-region split blocks both (D-01, D-03) | closed |
| T-03-07 | Tampering | ApprovalToken / token_valid | high | mitigate | Token bound to sha256 of canonical summary JSON; mismatch refuses compute; last approved ledger row (D-05, CR-01) | closed |
| T-03-08 | Tampering | write_approvals first-row win | high | mitigate | Append-only audit; compute uses last approved row so a stale first token cannot license new geometry | closed |
| T-03-10 | Tampering | reject_repair unread sidecars | high | mitigate | exclude omits kind from approved totals (status excluded, total None); repick refuses handles at confirm (D-10, CR-03) | closed |
| T-03-11 | Tampering | _cmd_discover write_profile | high | mitigate | load_profile when profile.json exists; write default only when absent (CR-05, MAP-01) | closed |
| T-03-12 | Tampering | _lwpolyline_vertices / _polyline_vertices | high | mitigate | Replace bulged segments with ordered flattened samples via _densify_virtual / ARC_SAGITTA; off-chord tests; POLYLINE honors vertex bulge (CR-04) | closed |
| T-03-13 | Tampering | compute without units checkpoint | high | mitigate | compute_section_areas refuses unless units_confirmed is True; areas.json copies insunits and gap_tolerance (D-09, WR-04) | closed |
| T-03-SC | Tampering | package installs | low | accept | No new packages in phase 03; ezdxf 1.4.4 and shapely 2.1.2 already pinned from CLAUDE.md / RESEARCH | closed |

*Status: open · closed · open — below {block_on} threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-03-01 | T-03-SC | No new packages added in phase 03; ezdxf/shapely already pinned and audited in phase 01/02 | orchestrator | 2026-09-01 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-01 | 13 | 13 | 0 | gsd-security-auditor (L1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-01
