---
phase: 08-carryover-gates-and-agy-tracer
plan: 01
subsystem: kcs-core
tags: [pdf, calibration, fail-closed, pytest, regression, mcp]

# Dependency graph
requires:
  - phase: 07-confirmed-pdf-image-ingest
    provides: pdfimg derive_calibration/anchor marking, committed golden fixtures + golden gate tests, MCP calibration tools
provides:
  - BASE-01 baseline evidence: real full-suite run on committed HEAD 4a260b7 (340 passed, 0 failed, 0 skipped), recorded in evidence/BASE-01-baseline.md
  - Fail-closed derive_calibration: zero horizontal page distance / zero vertical page delta are propose-time D-05 errors; both scales must be positive Decimals before any calibration block exists
  - CR-01 regression tests at unit layer (test_fail_closed_same_y_v_anchors) and MCP-envelope layer (test_calibration_propose_same_y_v_anchors_error_envelope)
affects: [08-02 (WR expansion tasks), 08-04 (host_probe/tracer session), 08-05 (D-16 UAT), Phase 09+ PDF ops]

# Actuals (#2632) — pairs with the plan's `estimate` to calibrate future estimates.
actuals:
  tokens: 2040
  tasks: 2
  commits: 3

# Tech tracking
tech-stack:
  added: []   # no new dependency (plan-conformant)
  patterns:
    - "Fail-closed scale derivation: zero page distance between distinct marked anchors is an aggregate PdfImgError at propose time, never a persisted 'None' scale (07-REVIEW CR-01 fix shape)"
    - "One core fix -> CLI/MCP parity for free: PdfImgError inside op_pdf_calibration_propose maps to the shared five-key error envelope"

key-files:
  created:
    - .planning/phases/08-carryover-gates-and-agy-tracer/evidence/BASE-01-baseline.md
  modified:
    - src/kcs_core/pdfimg.py
    - tests/test_pdf_calibration.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "Baseline run first, on committed HEAD with a clean tree: A4 answered by a real run (340 passed, exit 0) — no RED escalation was needed"
  - "CR-01 fixed at the shared core per the 07-REVIEW fix shape; normalize-time Decimal('None') conversion and AEA/rounding code untouched; golden fixtures byte-identical"

patterns-established:
  - "Tracer-slice proof: smallest real path (one core guard + unit test + MCP envelope test) proves the fix architecture before WR expansion in 08-02"
  - "Baseline evidence record: command, date, counts, skip audit, HEAD sha in evidence/BASE-01-baseline.md (resolves RESEARCH open question 4)"

requirements-completed: [BASE-01, PDF-01]

coverage:
  - id: D1
    description: "Pre-change baseline regression honestly recorded: command, date, counts (340 collected / 340 passed / 0 failed / 0 skipped / 0 xfail), skip audit, HEAD sha 4a260b7 in evidence/BASE-01-baseline.md"
    requirement: BASE-01
    verification:
      - kind: e2e
        ref: "uv run pytest -q -> '340 passed, 11 warnings in 189.75s', exit 0 (run twice this session, logged; evidence file records both)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Fail-closed derive_calibration at the shared core: zero horizontal page distance, zero vertical page delta, and non-positive/None scales are D-05 errors; no calibration artifact persisted in those cases"
    requirement: PDF-01
    verification:
      - kind: unit
        ref: "tests/test_pdf_calibration.py::test_fail_closed_same_y_v_anchors (RED at 16eb09f, GREEN at 4975cce)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Same-y distinct-x V anchors through the MCP pdf_calibration_propose tool return the five-key error envelope naming 'vertical page delta is zero' and D-05, with no calibration artifact written"
    requirement: PDF-01
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py::test_calibration_propose_same_y_v_anchors_error_envelope (in-memory MCP session; RED at 16eb09f showing the live bug 's_h=0.1, s_v=None' accepted, GREEN at 4975cce)"
        status: pass
    human_judgment: false

# Metrics
duration: 13min
completed: 2026-09-09
status: complete
---

# Phase 08 Plan 01: Carryover Gates and AGY Tracer — Baseline + CR-01 Tracer Summary

**Pre-change baseline proven green on committed code (340 passed, 0 skipped), then the CR-01 calibration bug fixed fail-closed at the shared core and proven end-to-end through the MCP error envelope with two named regression tests.**

## Performance

- **Duration:** 13 min
- **Started:** 2026-09-09T07:48:16Z
- **Completed:** 2026-09-09T08:01:23Z
- **Tasks:** 2/2
- **Files modified:** 4

## Accomplishments
- BASE-01 closed with a real run: full suite on committed HEAD `4a260b7` (clean tree) — 340 collected, 340 passed, 0 failed, 0 errors, 0 skipped, 0 xfail, exit 0; skip/xfail audit (the only "skip" match is a passing test *named* `test_xlsx_fully_empty_row_still_skipped`; `requires_excel` tests all ran); `tests/test_golden.py` (12) + `tests/test_golden_gate.py` (10) ran with 0 skipped. RESEARCH assumption A4 and open question 4 resolved (estimate said confidence low; the claim "340 passed" reproduces exactly).
- CR-01 (CARRY-03) fixed fail-closed in `derive_calibration` exactly per the 07-REVIEW shape: zero horizontal page distance and zero vertical page delta are propose-time errors; `s_h`/`s_v` must be non-None positive Decimals before any calibration block is returned — a degenerate calibration (`s_v="None"`) can no longer be proposed, hashed, persisted, or approved.
- Proven end-to-end on the tracer slice: the in-memory MCP test failed against current code with the live bug visible (`'calibration proposal for section pdf-p0-30620 (s_h=0.1, s_v=None)'` returned `ok`), then passed after the one-function core fix — CLI/MCP parity for free, no driver-specific code.

## Task Commits

1. **Task 1: Run and record the pre-change baseline regression (BASE-01)** - `e8bdc15` (docs)
2. **Task 2: CR-01 tracer — fail-closed calibration from MCP tool to core, with regression tests** - `16eb09f` (test, RED) + `4975cce` (feat, GREEN)

**Plan metadata:** committed after state updates (docs: complete plan)

## Files Created/Modified
- `.planning/phases/08-carryover-gates-and-agy-tracer/evidence/BASE-01-baseline.md` - baseline regression evidence (command, date, counts, skip audit, HEAD sha, A4 resolution)
- `src/kcs_core/pdfimg.py` - `derive_calibration` fail-closed scale derivation (+15/-2; normalize-time conversion, AEA/rounding untouched)
- `tests/test_pdf_calibration.py` - `test_fail_closed_same_y_v_anchors` (same-y distinct-x V anchors raise PdfImgError naming zero delta + D-05; nothing persisted)
- `tests/test_kcs_mcp.py` - `test_calibration_propose_same_y_v_anchors_error_envelope` (MCP envelope status "error", five keys, D-05 wording, no artifact)

## Decisions Made
- Ran the baseline before touching any source, with `git status --porcelain tests/ src/` verified empty at HEAD `4a260b7` — the evidence records a committed state, not a working tree.
- Applied the 07-REVIEW CR-01 fix verbatim at the shared core instead of any driver-side patch, keeping one numeric path and free CLI/MCP envelope parity (project constraint).
- Committed the two regression tests as a separate RED commit (`16eb09f`) before the fix (`4975cce`) so the bug evidence is preserved in history.
- Tracer feedback gate: interactive run, `human_verify_mode=end-of-phase`, verify automated-only → re-ran the verify (2 named tests + quick suite 42 passed + full suite 342 passed, exit 0) and continued without a synthesized checkpoint.

## Deviations from Plan

None - plan executed exactly as written. (Test-first flow produced one extra commit within Task 2 — the plan's own TDD-shaped action steps — not a deviation.)

## Issues Encountered
None. Baseline was green; both CR-01 tests went RED → GREEN on the first fix attempt; full suite green after the fix (342 passed, exit 0).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- 08-02 (WR expansion: `require_recorded_source`, `_token` gate filter, WR-01 splat, WR-06/WR-07) can build on a recorded green baseline and the proven fix-at-core architecture; the same-y regression test now guards every future `derive_calibration` change.
- Golden fixtures `tests/golden/k95_km30620_km30800.json` and `tests/golden/k98_km30087_km30220.json` are byte-identical post-fix (`git diff --stat tests/golden/` empty); the approved AEA method and rounding rules are untouched.
- 11 pre-existing `PytestUnraisableExceptionWarning` GC warnings (`ZipFile.__del__` in test_dossier/test_tabular) noted in the evidence file as out-of-scope; not a blocker.

## Self-Check: PASSED

All five created/modified files verified on disk; all three commits (`e8bdc15`, `16eb09f`, `4975cce`) verified in git log.

---
*Phase: 08-carryover-gates-and-agy-tracer*
*Completed: 2026-09-09*