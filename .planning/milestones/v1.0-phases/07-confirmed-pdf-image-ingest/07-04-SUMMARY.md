---
phase: 07-confirmed-pdf-image-ingest
plan: 04
subsystem: [audit, pdf-ingest, testing]
tags: [audit-pack, calibration-evidence, approval-tokens, golden-gate, d16-uat]

requires:
  - phase: 07-confirmed-pdf-image-ingest
    plan: 02
    provides: kcs_core.pdfimg summaries carrying calibration/calibration_hash/transform, HOST_SEQUENCE, two-step tokens
  - phase: 07-confirmed-pdf-image-ingest
    plan: 03
    provides: raster_draft provenance copied onto every written summary
  - phase: 06-audit-pack-and-one-core
    provides: build_audit/write_audit/classify_decisions, D-15 current-hash classification, draft/accepted gate
provides:
  - "audit._geometry projects summary PDF evidence verbatim when present: source, page, region, calibration (anchors, s_h/s_v, tim/datum), calibration_hash, transform, raster_draft — never recomputed, never invented"
  - "audit._decision_key classifies approvals rows by gate: pdf_calibration -> pdf:calibration:{sid}, pdf_geometry -> pdf:geometry:{sid}; CAD confirm rows keep areas:confirm:{sid}"
  - "audit._current_hashes adds pdf:calibration:{sid}=hash(calibration block) and pdf:geometry:{sid}=hash(full summary) so D-14 two-token approvals classify effective"
  - "Regression locks: PDF-only runs stay audit-DRAFT.json with verify_golden fail-closed on missing tabular.json; HOST_SEQUENCE documented work-copy contract"
affects: [phase-verification, ing-05 sign-off]

actuals:
  tokens: 3200
  tokens_note: chars/4 over the realized 07-04 diff (2 files, ~208 insertions, 23 deletions ≈ 12.8 KB diff)
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Audit projection is copy-only: _geometry extends the per-section entry with named summary keys when present and invents nothing for CAD sections (T-07-02, T-07-06)"
    - "PDF gate lookups mirror the D-14 token content-hash contract: calibration gate hashes the calibration block, geometry gate hashes the full summary"

key-files:
  created:
    - .planning/phases/07-confirmed-pdf-image-ingest/07-USER-SETUP.md
  modified:
    - src/kcs_core/audit.py
    - tests/test_audit.py

key-decisions:
  - "Projection-only: _geometry copies the seven named summary keys verbatim when present and adds nothing — a CAD summary carries none of them, so existing audit payloads are byte-identical in shape (T-07-02, T-07-06)"
  - "pdf:geometry:{sid} current hash = summary_hash(full summary), identical content to what geometry_token hashes, so a D-11 line edit that rewrites the summary correctly supersede-stales the prior geometry row (D-14/D-15)"
  - "LEDGERS tuple, golden_gate.py and pdfimg.py all untouched — golden gate and PDF core are out of this plan's write scope"

requirements-completed: [ING-05]

coverage:
  - id: D1
    description: "PDF calibration/transform/draft evidence is visible in the audit geometry chain instead of dropped at projection time (ING-05, D-05, D-06, D-10, D-13)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_audit.py::test_pdf_calibration_in_geometry_chain"
        status: pass
    human_judgment: false
  - id: D2
    description: "The two PDF gates classify with distinct keys (pdf:calibration:{sid} / pdf:geometry:{sid}); CAD confirm rows unchanged; post-edit geometry keeps approved hash + replacing hash (D-14, D-15)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_audit.py::test_pdf_decision_keys"
        status: pass
    human_judgment: false
  - id: D3
    description: "A PDF-only run with confirmed areas but no tabular.json writes audit-DRAFT.json, never audit.json; verify_golden fails closed on missing tabular.json (RESEARCH open question 2)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_audit.py::test_pdf_only_run_stays_draft"
        status: pass
    human_judgment: false
  - id: D4
    description: "HOST_SEQUENCE documents the D-16 work-copy contract: plot/PDF export into run/work, never a save of the recorded source (D-16, T-07-03)"
    requirement: ING-05
    verification:
      - kind: unit
        ref: "tests/test_audit.py::test_pdf_host_sequence_documents_work_copy"
        status: pass
    human_judgment: false
  - id: D5
    description: "D-16 paired UAT exercise: work-copy plot of BVHC dao dap dot 13.dwg flows through kcs pdf with real anchors, compared against confirmed DWG geometry; source hash unchanged"
    requirement: ING-05
    verification: []
    human_judgment: true
    rationale: "End-of-phase human UAT on AutoCAD + the sample DWG (see 07-USER-SETUP.md); by plan instruction no chainage/anchor/metre fixture is invented by code — the exercise is marked during UAT"

duration: 8min
completed: 2026-09-06
status: complete
---

# Phase 07 Plan 04: Audit Projection of PDF Calibration and D-16 Host Sequence Summary

**PDF calibration/transform/raster-draft evidence now survives into the audit geometry chain with two dedicated gate keys (`pdf:calibration:{sid}` / `pdf:geometry:{sid}`), PDF-only runs stay `audit-DRAFT.json` behind the untouched golden gate, and the D-16 work-copy HOST_SEQUENCE is locked by test — ING-05's audit-trail closure.**

## Performance
- **Duration:** 8 min
- **Started:** 2026-09-06T01:38:47Z
- **Completed:** 2026-09-06T01:45:55Z
- **Tasks:** 2
- **Files modified:** 2 (+ 07-USER-SETUP.md created)

## Accomplishments
- `audit._geometry` projects each PDF section's summary evidence verbatim — `source`, `page`, `region`, the whole `calibration` block (h/v anchors, s_h, s_v, tim, datum, datum_elev), `calibration_hash`, `transform` and `raster_draft` — only when the keys exist; unselected discovered paths stay omitted (D-02 unchanged).
- `audit._decision_key` branches approvals rows on `gate`: `pdf_calibration` → `pdf:calibration:{sid}`, `pdf_geometry` → `pdf:geometry:{sid}`; rows without those gates still key `areas:confirm:{sid}`.
- `audit._current_hashes` adds the two PDF lookups per summary with a calibration block: `pdf:calibration:{sid}` = hash of the calibration mapping, `pdf:geometry:{sid}` = hash of the full summary — a D-11 line edit now correctly supersede-stales the old geometry row while the calibration token stays effective.
- Regression locks: `test_pdf_only_run_stays_draft` pins that a PDF-only run (confirmed areas, no tabular.json) stays `audit-DRAFT.json` and `verify_golden` raises `GoldenGateError`; `test_pdf_host_sequence_documents_work_copy` pins HOST_SEQUENCE as plot-to-run/work with a read-only source and no save instruction.
- D-16 recorded as the named end-of-phase human UAT item in `07-USER-SETUP.md` — no chainage/anchor/metre invented by code.
- Golden gate untouched: `golden_gate.py`, `pdfimg.py` and `tests/fixtures/` have zero diff.
- Full suite: **325 passed / 0 failed** (was 321; +4 new tests).

## Task Commits
1. **Task 1 (RED): PDF audit-projection tests** - `941ee75` (test)
2. **Task 1 (GREEN): project PDF calibration into audit and classify two gates** - `cc49db0` (feat)
3. **Task 2: lock the D-16 work-copy HOST_SEQUENCE** - `af43981` (test)

**Plan metadata:** docs commit "docs(07-04): complete audit projection of PDF calibration and D-16 host sequence plan"

## Files Created/Modified
- `src/kcs_core/audit.py` - _geometry PDF-evidence projection, _decision_key gate branch, _current_hashes pdf:calibration/pdf:geometry lookups
- `tests/test_audit.py` - test_pdf_calibration_in_geometry_chain, test_pdf_decision_keys, test_pdf_only_run_stays_draft, test_pdf_host_sequence_documents_work_copy
- `.planning/phases/07-confirmed-pdf-image-ingest/07-USER-SETUP.md` - D-16 paired UAT checklist (AutoCAD work-copy plot + source-hash check)

## Decisions Made
- Projection is copy-only: the seven named keys are copied from the summary when present and nothing is recomputed or defaulted — a CAD summary carries none of them so existing audit shape is unchanged (T-07-02, T-07-06 mitigations).
- `pdf:geometry:{sid}` hashes the full summary (same content `geometry_token` hashes), so the D-14 two-token contract and the classifier agree on what "current geometry" means.
- `LEDGERS` tuple unchanged; PDF tokens continue to ride `approvals.json` with their gate field (07-02 discretion upheld).
- `golden_gate.py` and `pdfimg.py` untouched per plan acceptance criteria.

## Deviations from Plan

None - plan executed exactly as written.

### Test-outcome notes (not behavior deviations)
- `test_pdf_only_run_stays_draft` passed on first run: the draft-gating it pins already exists (06-03 `build_audit`), so it is a regression lock, not new behavior — same precedent as Wave 0's `test_draft_while_unresolved`.
- `test_pdf_host_sequence_documents_work_copy` passed on first run: HOST_SEQUENCE was authored in 07-02 with the documented shape and this plan explicitly only reads it.
- Task 1's TDD gate sequence is valid in git history: the `test(07-04)` commit (941ee75) precedes the `feat(07-04)` commit (cc49db0); at the test commit's tree state the three tests fail against the unmodified audit.py (verified RED before implementation).

**Total deviations:** 0 auto-fixed.
**Impact on plan:** none.

## Issues Encountered
None

## Authentication Gates
None

## User Setup Required
See `07-USER-SETUP.md` — the D-16 paired exercise on the sample DWG (work-copy plot, `kcs pdf` flow, source-hash check). Unit tests do not require AutoCAD.

## Known Stubs
None - no placeholder data paths; all four new tests exercise real persisted artifacts.

## Requirements
ING-05 marked complete after this plan (the shared-ID gate now ready with the 07-04 summary on disk).

## Next Phase Readiness
- **Phase 07 is complete (plan 4 of 4).** All Wave 0 contracts are GREEN; full suite 325 passed / 0 failed.
- Ready for phase verification: ING-05 audit trail closes here — PDF calibration evidence, gate classification and draft gating are all test-locked; the only remaining item is the human D-16 UAT recorded in 07-USER-SETUP.md.

## Self-Check: PASSED
- `src/kcs_core/audit.py` and `tests/test_audit.py` exist on disk and are committed (git diff HEAD --stat over src/ is empty — nothing dangling).
- Commit `941ee75` (test RED), `cc49db0` (feat GREEN), `af43981` (test Task 2) all exist — git log.
- Acceptance criteria verified: _geometry copies the named PDF keys incl. transform/raster_draft; _decision_key distinguishes the two gates; golden_gate.py and pdfimg.py unmodified (zero diff); no new binary under tests/fixtures.
- Task 1 verify EXIT=0 (26 passed); Task 2 verify EXIT=0; full suite `uv run pytest -q` EXIT=0, 325 passed / 0 failed.
- ruff check + format clean on both touched files.

---
*Phase: 07-confirmed-pdf-image-ingest*
*Completed: 2026-09-06*