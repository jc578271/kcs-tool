---
phase: 09-vector-pdf-and-xlsx-evidence
plan: 03
subsystem: evidence
tags: [culvert, pdf, pymupdf, rotation, regions, cluster, approvals, mcp, cli, preview]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence (plans 01-02)
    provides: culvert.py tracer (CulvertError, derotate_user_rect, propose_fields,
      _culvert_token), ops culvert ops + op_pending walk, audit
      culvert:extract/scope keys, require_recorded_source/require_run_artifact
      guards, CLI `kcs culvert` + six MCP culvert_* tools, Wave 0 pinned tests
provides:
  - culvert.propose_region -> run/culvert/regions/{region_id}.json + .png:
    rect_render kept verbatim, rect_unrotated derotated, rotation/space/status
    (proposed|kept|dropped|pending); whole-page rect stays pending with a D-03
    basis (D-03)
  - culvert.decide_region: keep only from proposed; drop from
    proposed/pending/kept deletes nothing; unknown ids name candidates (D-03)
  - culvert.load_region + cluster view JSON ({region_id}.cluster.json) with
    field_id/raw/value/locator/cluster_id words and in-clip drawing count
    beside the region (D-07)
  - propose_fields rect XOR region_id: kept region only, cluster_id +
    preview_png on every proposal (D-03, D-07)
  - ops.op_culvert_region_propose / op_culvert_region_decide;
    op_culvert_propose accepts region_id as an alternative to rect
  - CLI `kcs culvert --region/--keep-region/--drop-region/--region-id` and MCP
    culvert_region_propose / culvert_region_decide (+ culvert_propose
    region_id pass-through)
affects: [09-04-grids, 09-05-xlsx, 09-06-conventions, 11-culvert-takeoff]

# Actuals (#2632)
actuals:
  tokens: 8750
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []  # no new packages; pymupdf/openpyxl already human-approved (T-09-SC)
  patterns:
    - "Region gate as a status write, not a ledger row: decide_region rewrites
       the region JSON status and extract via region_id reads that status -
       keep is granted only from proposed, drop deletes nothing"
    - "Preview overlay drawn in unrotated space: pymupdf Shape/get_drawings and
       get_text share the unrotated mediabox space on rotation-270 pages, so
       the DEROTATED caller rect lands exactly on the marked location of the
       rendered pixmap (empirically probed, RESEARCH Pattern 4)"
    - "D-07 cluster view: {region_id}.cluster.json carries field_id/raw/value/
       locator/cluster_id per contained word plus drawing_count in-clip"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_evidence.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "drop is granted from proposed, pending AND kept (the plan names proposed/
     pending; test_pdf04_region_keep_required_before_extract drops a KEPT
     region) while keep stays only-from-proposed — a kept region can be
     revoked, a pending whole-page region must first be edited smaller"
  - "Cluster view JSON is written by propose_fields (not propose_region): the
     D-07 field_id is the evidence_id propose_fields creates, so the cluster
     list rides the extract proposal with the in-clip drawing count"
  - "region id charset guard reuses pdfimg._valid_section_name before any path
     is built under regions/ (T-09-06); auto ids are p{page}-r{N} counting only
     region records, never the .cluster.json views"

patterns-established:
  - "Region status machine: proposed -> kept (keep) / dropped (drop);
     re-propose with the same region_id is the edit path back to proposed or
     pending — extract via region_id requires kept, every other status refuses
     naming region_id and status (D-03)"

requirements-completed: [PDF-04]

# Coverage metadata (#1602) — one entry per shipped deliverable.
coverage:
  - id: D1
    description: "Derotated locators on a rotation-270 page: a render-space rect
      yields the word only after derotate_user_rect; locators record space
      unrotated_mediabox + rotation 270 + mediabox/cropbox/bbox as four Decimal
      strings; a locked run refuses propose (PDF-04, T-09-05, T-09-02)"
    requirement: PDF-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf04_derotated_rect_contains_words"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf04_locator_records_rotation_and_space"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf04_locked_run_refuses_propose"
        status: pass
    human_judgment: false
  - id: D2
    description: "Region propose writes region JSON + non-empty preview PNG under
      run/culvert/regions (rect_render verbatim, rect_unrotated derotated,
      space/rotation recorded); a whole-page rect is status pending with its
      D-03 basis and re-proposing the same region_id is the edit path (D-03)"
    requirement: PDF-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf04_region_preview_written"
        status: pass
      - kind: e2e
        ref: "CLI: kcs culvert --region --rect 70,380,260,520 wrote p0-r1.json + p0-r1.png (runs/20260910-122656-cli_region_e2e smoke, tmp dir removed)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Region decide keep/drop gates extract: proposed/pending/dropped
      region_id calls refuse naming region_id and status; after keep the same
      propose succeeds and writes cluster_id + preview_png on proposals plus the
      D-07 cluster view (words + drawing_count in-clip); after drop it refuses
      again and nothing already extracted is deleted (D-03, D-07)"
    requirement: PDF-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_evidence.py#test_pdf04_region_keep_required_before_extract"
        status: pass
      - kind: e2e
        ref: "CLI: --propose refused (proposed) -> --keep-region -> --propose ok (proposal 8499bbd8-p0-1 + p0-r1.cluster.json) -> --drop-region -> refused, proposal survives"
        status: pass
    human_judgment: false
  - id: D4
    description: "MCP culvert_region_propose / culvert_region_decide wrap the same
      ops: five D-10 envelope keys, artifacts include the preview PNG path,
      decide keep returns data.status kept; INTEGRATE_TOOLS exact set updated"
    verification:
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_region_propose_envelope"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_culvert_region_decide_envelope"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D5
    description: "CLI `kcs culvert --region / --keep-region / --drop-region /
      --region-id` routes to op_culvert_region_propose / op_culvert_region_decide
      and `--propose --region-id` extracts through a kept region only"
    verification:
      - kind: e2e
        ref: "kcs culvert --help (parser builds with --region/--keep-region/--drop-region/--region-id in the mutually exclusive action group) + CLI e2e flow above"
        status: pass
    human_judgment: false

# Metrics
duration: 20min
completed: 2026-09-10
status: complete
---

# Phase 9 Plan 03: Derotated Locators + Region Propose/Decide Summary

**PDF-04 containment now survives rotation-270 through derotate-first locators,
and the engineer keeps/edits/drops a marked region — preview PNG beside the
source, cluster view JSON with the in-clip drawing count, and detail extract
via region_id running only after keep (PDF-04, D-03, D-07).**

## Performance

- **Duration:** 20 min
- **Started:** 2026-09-10T05:07:44Z
- **Completed:** 2026-09-10T05:27:34Z
- **Tasks:** 3 of 3
- **Files modified:** 6 (all pre-existing; none created)

## Accomplishments
- Task 1 (PDF-04): the three named tests — derotated containment on the
  rotation-270 fixture, locator space/rotation/box strings, locked-run refusal —
  verified green; the implementation already landed with 09-01's tracer
  (derotate_user_rect + derotate-first propose_fields + LOCATOR_SPACE fields)
- Task 2 (D-03, D-07): `culvert.propose_region` (rect_render verbatim,
  rect_unrotated derotated, whole-page pending with D-03 basis, preview PNG on
  a work copy), `culvert.decide_region` (keep only from proposed; drop from
  proposed/pending/kept deletes nothing; unknown ids name candidates),
  `load_region`, and propose_fields rect XOR region_id with cluster_id/
  preview_png + the cluster view JSON beside the region
- Task 3: `kcs culvert --region/--keep-region/--drop-region/--region-id`, MCP
  culvert_region_propose / culvert_region_decide, culvert_propose region_id
  pass-through; INTEGRATE_TOOLS + PROPOSAL_APPROVE_NAMES updated
- Full non-culvert suite: 374 passed (372 baseline + 2 new envelope tests);
  `git diff --stat tests/golden/` empty

## Task Commits

Each task was committed atomically:

1. **Task 1: Derotated locators on a 270-degree synthetic page (PDF-04)** — no commit (verified only; implementation and the three pinned tests already landed in 09-01 commits 94ea06f/b452ba9)
2. **Task 2: Region propose + cluster preview (D-03, D-07)** - `c4cdd76` (test RED) + `399f113` (feat GREEN)
3. **Task 3: CLI/MCP region propose and keep/drop (D-03)** - `936cdd5` (feat)

_Note: Task 2 followed the full TDD cycle (RED evidence 09-03-red-task2.json,
verdict RED_EVIDENCE_OK). No refactor commit: no post-green cleanup changed
behaviour. Task 1's RED phase was not applicable — the feature already exists._

## Files Created/Modified
- `src/kcs_core/culvert.py` - propose_region, decide_region, load_region,
  _region_json_path/_region_candidates, propose_fields region path + cluster
  view JSON
- `src/kcs_core/ops.py` - op_culvert_region_propose, op_culvert_region_decide,
  op_culvert_propose region_id parameter
- `src/kcs_cli/main.py` - --region/--keep-region/--drop-region actions +
  --region-id option + routing
- `src/kcs_mcp/server.py` - culvert_region_propose, culvert_region_decide;
  culvert_propose passes region_id through
- `tests/test_culvert_evidence.py` - test_pdf04_region_preview_written,
  test_pdf04_region_keep_required_before_extract
- `tests/test_kcs_mcp.py` - INTEGRATE_TOOLS/PROPOSAL_APPROVE_NAMES +
  test_culvert_region_propose_envelope + test_culvert_region_decide_envelope

## Decisions Made
- drop is granted from proposed, pending AND kept: the plan's own
  test_pdf04_region_keep_required_before_extract drops a KEPT region
  ("after drop, it errors again"), so kept→dropped must be legal; keep stays
  only-from-proposed per the plan text, and a pending whole-page region must be
  edited smaller before it can ever be kept (D-03).
- The D-07 cluster view is written by propose_fields, not propose_region: its
  field_id is the evidence_id propose_fields creates, and the view lists every
  contained word plus drawing_count in-clip so the operator sees the region,
  not a glyph crop.
- The region preview draws the DEROTATED rect: a live probe on a rotation-270
  page showed pymupdf Shape/get_drawings and get_text share the unrotated
  mediabox space, so the derotated rect lands exactly on the marked location of
  the rendered pixmap (RESEARCH Pattern 4 confirmed empirically).
- MCP culvert_propose gained an optional region_id (rect became optional) so
  the kept-region extract path has the same surface on CLI and MCP (RUN-01).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Region id generation collided and overwrote a proposed region**
- **Found during:** Task 2 GREEN
- **Issue:** `_region_candidates` was called with the missing-file path in one
  call site and the regions dir in another; with the dir passed as
  `path.parent` the glob found nothing, so a second auto propose_region reused
  `p0-r1` and silently overwrote the first region (caught by
  test_pdf04_region_keep_required_before_extract).
- **Fix:** `_region_candidates(regions_dir)` takes the regions directory;
  decide/load pass `path.parent`.
- **Files modified:** src/kcs_core/culvert.py
- **Verification:** test_pdf04_region_keep_required_before_extract passes; the
  whole-page region gets a fresh id (p0-r2)
- **Committed in:** 399f113 (part of task commit)

**2. [Process - Task 1 verification-only] No Task 1 commit: feature pre-exists**
- **Found during:** Task 1
- **Issue:** the three named pdf04 tests and their implementation
  (derotate_user_rect, derotate-first containment, locator
  space/rotation/boxes) landed with 09-01's tracer — the plan's own interfaces
  note "propose_fields in 09-01 already takes a rect; change it to derotate
  first (if not already)".
- **Fix:** verified the three tests green (3 passed) and checked every Task 1
  acceptance criterion against the existing code; no code change to commit.
- **Files modified:** none
- **Verification:** `uv run pytest tests/test_culvert_evidence.py::test_pdf04_derotated_rect_contains_words tests/test_culvert_evidence.py::test_pdf04_locator_records_rotation_and_space tests/test_culvert_evidence.py::test_pdf04_locked_run_refuses_propose -q` → 3 passed
- **Committed in:** n/a (see TDD Gate Compliance)

**Total deviations:** 2 (1 x Rule 1 auto-fix, 1 process note on Task 1).
**Impact on plan:** none on the contract — the region API matches the plan's
artifact list; Task 1's contract was already satisfied by 09-01.

## TDD Gate Compliance
- Task 1 has NO `test(09-03)` RED commit: its three pdf04 tests were pinned by
  plan 09-01 (commit b452ba9) and went green with 09-01's tracer; the plan's
  Task 1 is the math that makes them true, which 09-01 already landed
  (`derotate_user_rect` + derotate-first `propose_fields`). Per tdd.md error
  handling ("Test doesn't fail in RED phase: Feature may already exist —
  investigate") the RED phase was verified-impossible and GREEN was the
  verification run itself. Flagged here per the fail-fast rule.
- Task 2 follows the full cycle: RED `test(09-03)` c4cdd76 (evidence
  09-03-red-task2.json, verdict RED_EVIDENCE_OK, 0 pass / 2 fail) precedes
  GREEN `feat(09-03)` 399f113.
- No refactor commit: no post-green cleanup changed behaviour.

## Issues Encountered
- The tdd-red-evidence checker only parses node:test TAP output, so the RED run
  was projected mechanically from the real pytest verdicts (0 pass / 2 fail,
  honest counts); the checker returned RED_EVIDENCE_OK.
- Wave 0 bodies still RED by design (7 of 27): test_pdf05_grid_keeps_row_col_title_unit
  and test_pdf05_unclear_grid_stays_pending now get PAST propose_region/
  decide_region and fail only on the missing op_culvert_grid_propose (09-04);
  the four ing08 bodies (09-05) and test_pdf06_convention_required_before_operand_approve
  (09-06) are untouched.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- 09-04 owns the two pdf05 bodies: its op_culvert_grid_propose runs against a
  KEPT region (the keep gate it needs is now enforced by decide_region /
  propose_fields region path)
- 09-05 owns the four ing08 bodies; 09-06 the pdf06_convention body and the
  culvert_operand audit hashes
- run/culvert/regions/{id}.json (+ .png + .cluster.json) and the kept-gate are
  the Phase 11 takeoff intake contract — changing the status machine later
  needs re-deciding every affected region

---
*Phase: 09-vector-pdf-and-xlsx-evidence*
*Completed: 2026-09-10*

## Self-Check: PASSED

- Files verified on disk: src/kcs_core/culvert.py, src/kcs_core/ops.py,
  src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_culvert_evidence.py,
  tests/test_kcs_mcp.py, 09-03-SUMMARY.md
- Commits verified: c4cdd76 (test RED), 399f113 (feat region core),
  936cdd5 (feat CLI/MCP), 454f27e (docs)
- Commits measured from ledger gsd-plan-head-before-09-03 (base a786da6): 4
  (3 task commits + 1 docs commit); working tree clean for src/ and tests/
- Full non-culvert suite 374 passed; git diff --stat tests/golden/ empty