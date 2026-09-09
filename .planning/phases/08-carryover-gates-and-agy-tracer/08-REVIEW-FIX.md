---
phase: 08-carryover-gates-and-agy-tracer
fixed_at: 2026-09-09T11:35:00Z
review_path: .planning/phases/08-carryover-gates-and-agy-tracer/08-REVIEW.md
iteration: 1
findings_in_scope: 7
fixed: 7
skipped: 0
status: all_fixed
---

# Phase 08: Code Review Fix Report

**Fixed at:** 2026-09-09T11:35:00Z
**Source review:** .planning/phases/08-carryover-gates-and-agy-tracer/08-REVIEW.md
**Iteration:** 1
**Scope:** critical_warning (CR-01, WR-01..WR-06; IN-01/IN-02 left untouched as directed)

**Summary:**
- Findings in scope: 7
- Fixed: 7
- Skipped: 0

**Test gates:** baseline 356 passed / 4 skipped before fixes (worktree, Office-host tests
skipped); 366 passed / 4 skipped after all fixes in the worktree, then re-run on the main
checkout after the fast-forward: 370 passed (the 4 requires_excel/requires_acad tests execute on
this machine). 10 new tests added. Lint (`ruff check`) shows only pre-existing errors — verified
identical on the base commit (`aec6ab4`) for every file touched; no new lint errors introduced.

**Where verification ran:** inside the isolated worktree
`.claude/worktrees/rf-08-1981-1788951426` (branch `gsd-reviewfix/08-1981`), using the main
checkout's project venv (`D:/cty566/kcs-tool/.venv/Scripts/python.exe -m pytest`) with the
worktree's own `src/` on pythonpath. The numbers are reproducible from the main checkout only
after the cleanup fast-forward lands these commits on `docs/phase-07-context`.

## Fixed Issues

### CR-01: Rejected calibration still licenses compute

**Status:** fixed — requires human verification (gating logic)
**Files modified:** `src/kcs_core/area.py`, `tests/test_area.py`
**Commit:** 3f4d143
**Applied fix:** Added `_calibration_licensed(run_dir, section_id, summary)`: a section under the
derived pdf namespace (`pdf-p\d+-`, same classifier `op_pending` uses — the review suggested a
plain `startswith("pdf-p")`; the regex is stricter and consistent) computes only while a
currently valid `pdf_calibration` token covers `summary["calibration"]`. A refusal row
(`approved: False`) on the live calibration un-licenses compute even though a standing geometry
token still hashes the full summary. Called from `compute_section_areas` (raises AreaError after
the existing token check) and from the `compute_areas` loop (pauses the run, omits the section).
CAD-confirm sections are untouched.
**Tests:** `test_rejected_calibration_blocks_compute` (reject row on the live calibration blocks
`compute_section_areas` and pauses `compute_areas`; an approved row for the same block licenses
Decimal(20) again), `test_cad_section_needs_no_calibration_token` (CAD section unchanged).
**Verification:** py_compile + `tests/test_area.py` 18 passed; full suite green.

### WR-01: Official reject/approve mutate a locked run

**Status:** fixed
**Files modified:** `src/kcs_core/ops.py`, `tests/test_ops.py`
**Commit:** 2d4b067
**Applied fix:** `op_pdf_calibration_approve` and `op_pdf_reject` now call
`pdfimg.require_run_artifact(run_dir, path)` after `resolve_calibration_path` and before loading
the proposal — the same guard geometry approve already had. A locked run returns the aggregate
error envelope and appends no approvals.json row.
**Test:** `test_official_pdf_decisions_refuse_locked_run` (both ops error after a source tamper;
no ledger row written).

### WR-03: Pending treats a recorded reject as still awaiting a decision

**Status:** fixed — requires human verification (decision-row matching logic)
**Files modified:** `src/kcs_core/ops.py`, `tests/test_ops.py`
**Commit:** b39ca1d
**Applied fix:** `op_pending` now collects every same-section `pdf_calibration` row. A
`token_valid` row keeps the item off the list (unchanged); a same-content-hash row that is NOT
approved (i.e. a recorded refusal) sets `action: "re-propose"` — never a second approve/reject
of the refused scales. Undecided new content still says "approve or reject".
**Tests:** `test_op_pending_rejected_calibration_says_repropose` (reject → `re-propose`;
re-propose with new content → `approve or reject` again).

### WR-04: Geometry pending advertises reject; `pdf_reject` writes calibration

**Status:** fixed — requires human verification (refusal guard condition)
**Files modified:** `src/kcs_core/ops.py`, `tests/test_ops.py`
**Commit:** e1f4e49
**Applied fix:** Two parts. (1) Geometry pending items now advertise `action: "approve"` — there
is no `pdf_geometry` reject path to offer. (2) `op_pdf_reject` refuses with an error naming both
gates when the section has an effective `pdf_geometry` token AND the proposal being rejected is
the exact calibration content that geometry was approved on (same content hash). **Adapted from
the review suggestion:** the review proposed refusing whenever an effective geometry token
exists; as applied, refusing NEW calibration content would also be blocked, which contradicts
D-04 (a refusal must be recordable) while causing none of the described harm — a refuse row on a
different hash cannot un-license the standing geometry. The narrow condition (effective geometry
token + same calibration content hash) blocks exactly the accidental-un-licensing case.
**Tests:** `test_op_pending_geometry_action_is_approve`,
`test_pdf_reject_refuses_when_geometry_approved` (reject of approved content refused, nothing
appended; reject of new content records and pending says `re-propose`). Helper
`_pdf_geometry_run` drives the real ops flow (calibrate → approve → geometry propose
[/approve]).

### WR-05: Bare-section resolve swallows missing calibration

**Status:** fixed — requires human verification (fallback condition)
**Files modified:** `src/kcs_core/ops.py`, `tests/test_ops.py`
**Commit:** bc5771d
**Applied fix:** `resolve_pdf_section_id` no longer falls back to the raw `--section` name when
`resolve_calibration_path` raises the missing-proposal error: write paths (raster draft, edit,
geometry approve) now fail closed with the existing "run kcs pdf --calibrate first" error
instead of creating orphan raw-named artifacts. Per the review's escape hatch, the raw name
resolves only when exactly one derived summary `pdf-p*-{section}.json` already exists; several
matches raise "matches several summaries" (mirrors `resolve_calibration_path` wording).
**Tests:** `test_resolve_pdf_section_id_without_calibration` (fail closed / resolve via existing
derived summary / ambiguous refused), `test_bare_draft_before_calibrate_fails_closed` (no orphan
`pdf/drafts/30620.json`). Existing `test_geometry_propose_resolves_bare_section` still passes
(draft after calibrate still resolves).

### WR-06: Line edit persists before overlay render

**Status:** fixed
**Files modified:** `src/kcs_core/pdfimg.py`, `tests/test_pdf_geometry.py`
**Commit:** 3ed5950
**Applied fix:** `edit_line_points` now renders the refreshed overlay BEFORE `write_summary` and
persists `overlay_png` on the summary in that same write. A render failure
(`require_recorded_source`, I/O) leaves the previous summary bytes on disk and propagates the
error; the persisted summary now records the overlay path instead of keeping it in memory only.
**Test:** `test_edit_overlay_failure_keeps_previous_summary` (render raises → byte-identical
summary on disk; render succeeds → persisted `overlay_png` matches).

### WR-02: `op_host_probe` fails open on a missing run

**Status:** fixed
**Files modified:** `src/kcs_core/ops.py`, `tests/test_ops.py`
**Commit:** aa4fcad
**Applied fix:** `require_run_artifact` and the artifact write share one try block. `FileNotFoundError`
(verify_sources reading a missing run.json) returns `error` with "no such run: {run_dir}";
`PdfImgError` maps through the aggregate envelope; any other `OSError` (write failure) surfaces
as an error envelope. The MCP tool keeps the five-key contract; status ok only ever means the
observation was recorded.

## Skipped Issues

None — all 7 in-scope findings were applied.

## Out of scope (left as-is)

- IN-01 (dead `pages_json` assignment) and IN-02 (`pdfimg._valid_section_name` private call) —
  Info tier, explicitly excluded by the fix scope.
- `area.assert_writable` (CAD/Excel write gate) still keys on `_token` only. CR-01 as reviewed
  scoped the calibration check to the two compute functions; the CAD-write path for pdf-p
  sections was not part of the finding. Flagged here in case the verifier wants the same gate
  on `assert_writable`.

---

_Fixed: 2026-09-09T11:35:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_