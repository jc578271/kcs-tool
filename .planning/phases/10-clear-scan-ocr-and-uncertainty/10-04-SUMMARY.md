---
phase: 10-clear-scan-ocr-and-uncertainty
plan: 04
subsystem: ocr
tags: [tesseract, tessdata, tessdata-fast, urllib, sha256, provenance, cli, mcp, pdf08, d09, d10, d11, d12]

# Dependency graph
requires:
  - phase: 10-clear-scan-ocr-and-uncertainty (10-01)
    provides: kcs_core.ocrimg (OcrError, require_ocr, ocr_status, DEFAULT_TESSDATA_DIR,
      per-user tessdata resolve order), op_ocr_status + CLI/MCP parity pattern,
      tests/test_ocr_runtime.py Wave-0 setup names
  - phase: 10-clear-scan-ocr-and-uncertainty (10-03)
    provides: pytest->TAP RED-evidence adapter (red_tap.py), named-error envelope
      shape the setup flow unblocks (kcs culvert --ocr-grid next action)
provides:
  - kcs_core.ocrimg.ocr_setup: D-09..D-12 permissioned per-user install support —
    TESSDATA_FAST table (official tesseract-ocr/tessdata_fast, tag
    tessdata_fast/main), dry-run dict (dest/languages/files/next_action, no
    network, no writes), confirm=True fetch-all-then-write of ONLY
    vie.traineddata + eng.traineddata, ocr.json provenance
    (schema_version/source/tag/files{lang,url,size,sha256}/checked_at) beside the
    dest, ocr_status re-run, D-11 unwritable-dest stop
  - ops.op_ocr_setup envelope: dry-run ok + ocr_setup permission checkpoint;
    confirm ok + ocr_trial checkpoint (D-12 invite, never auto-picked); NOT
    run-scoped; scan ops can never reach it (test_ocr_scan_op_no_install stays green)
  - CLI `kcs ocr --setup [--confirm] [--tessdata-dir]`; MCP tool ocr_setup;
    INTEGRATE_TOOLS updated
  - Rotated-page clip-OCR corrected: set_rotation(0) work copy renders the clip
    upright in unrotated_mediabox space (remove_rotation rendered the VIEW
    orientation sideways — probed); requires_tessdata mapping test now runs and
    passes with real vie+eng data
  - Machine state: %LOCALAPPDATA%/kcs-tool/tessdata holds vie/eng traineddata
    (sha256 recorded in %LOCALAPPDATA%/kcs-tool/ocr.json); ocr-status reports
    ready with a passing smoke
affects: [phase 11 culvert takeoff (reads approved OCR proposals/grids), phase 13
  AGY E2E (real scan OCR trial, D-12)]

# Actuals (#2632) — pairs with the plan's estimate (35000 tokens, 2 tasks, low confidence)
actuals:
  tokens: 6165    # chars/4 over the realized src/ + tests/ diff (24661 diff bytes, 347+/47-)
  tasks: 2
  commits: 3      # MEASURED: git rev-list --count fbb281c..HEAD (plan_head_before fbb281c)

# Tech tracking
tech-stack:
  added: []   # zero new packages — stdlib urllib.request for the confirm download only
  patterns:
    - "Permissioned install support as a SEPARATE op: dry-run lists dest/URLs/
       dest_paths behind an ocr_setup checkpoint; confirm downloads exactly the
       planned files; scan ops structurally cannot reach it (T-10-02)"
    - "Fetch-all-then-write: both traineddata payloads download and are
       refuse-empty checked BEFORE any byte is written — the two files land
       together or not at all"
    - "Rotated-page clip renders come from a set_rotation(0) single-page work
       copy (rotation forced, not baked) so clip rect and OCR coords share
       unrotated_mediabox space — no derotation matrix anywhere"

key-files:
  created: []
  modified:
    - src/kcs_core/ocrimg.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_ocr_runtime.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "op_ocr_setup(confirm: bool = False, tessdata_dir=None) is the pinned API —
     the 10-01 Wave-0 draft bodies (root=/dry_run=, ops._download_traineddata
     hook) were re-pinned in RED to the plan interfaces; ocr.json lives BESIDE
     the tessdata dir (parent / ocr.json), never a repo file, never run.json"
  - "confirm=True uses stdlib urllib.request on exactly the two official
     tesseract-ocr/tessdata_fast URLs, refuses empty payloads, hashes with
     kcs_core.run.sha256_file, and records url/tag/size/sha256/checked_at —
     no subprocess, no setx, no TESSDATA_PREFIX persistence, no pip, no
     Tesseract installer (D-10/D-11/T-10-SC)"
  - "D-11 stop is total: mkdir/write-probe AND the write loop raise a named
     OcrError naming the dest and 'do not elevate' — no admin fallback, no
     machine-wide retry elsewhere (T-10-11)"
  - "[Rule 1] Rotated-page OCR fix: the pymupdf remove_rotation partial-OCR
     formula probed rendering the VIEW orientation (text sideways, OCR garbage);
     a set_rotation(0) work copy (rotation forced, NOT baked) renders the clip
     upright in unrotated space, so the derotation back-mapping is deleted —
     OCR page-points map by ratio straight into unrotated_mediabox"
  - "The real download ran ONCE with explicit user approval at the
     gate=blocking-human checkpoint (D-09/D-10): 531,275 B vie + 4,113,088 B eng
     from tesseract-ocr/tessdata_fast/main, sha256 recorded; skip was offered
     and not taken. PDF-08 marked complete at 10-04 close (last declarer)"

patterns-established:
  - "Machine assets get repo-side provenance: ocr.json beside the per-user dest
     records source org/tag/size/sha256/checked_at so the diagnostic and any
     audit can re-verify what was installed and from where"
  - "Render-space invariant for clip OCR: the raster is ALWAYS in unrotated
     space (rotation 0 page or set_rotation(0) work copy) — word mapping is a
     plain ratio into the clip, one code path for every page"

requirements-completed: [PDF-08]

coverage:
  - id: D1
    description: Permissioned per-user tessdata install support through all
      three drivers — kcs ocr --setup [--confirm], MCP ocr_setup(confirm,
      tessdata_dir), one shared op_ocr_setup; dry-run lists dest/official
      tessdata_fast URLs/dest paths/languages behind an ocr_setup checkpoint
      with no network call and no writes
    requirement: PDF-08
    verification:
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_setup_dry_run_no_network
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_parity_ocr_setup
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher
        status: pass
    human_judgment: false
  - id: D2
    description: confirm=True downloads ONLY the two planned files via
      fetch-all-then-write, refuses empty payloads, and records
      url/tag/size/sha256/checked_at in ocr.json beside the dest; executed ONCE
      on this machine with explicit user approval at the blocking-human
      checkpoint (dest + URLs + tag shown before any fetch)
    requirement: PDF-08
    verification:
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_setup_confirm_mocked
        status: pass
      - kind: other
        ref: "executor-run: op_ocr_setup(confirm=True) -> status ok; ocr.json on
          disk with sha256 79df64ca... (vie, 531275 B) and 7d4322bd... (eng,
          4113088 B); ocr_status reports languages {vie: true, eng: true},
          missing [], smoke ok"
        status: pass
    human_judgment: false
  - id: D3
    description: Setup never changes machine-wide env and never spawns an
      installer — no setx, no subprocess, no TESSDATA_PREFIX write (dry-run or
      confirm); scan ops structurally cannot install (separate op, sentinel
      test stays green); an unwritable dest stops with a named D-11 error and
      no fallback
    requirement: PDF-08
    verification:
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_no_setx
        status: pass
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_scan_op_no_install
        status: pass
      - kind: unit
        ref: tests/test_ocr_runtime.py#test_ocr_setup_unwritable_dest_stops
        status: pass
    human_judgment: false
  - id: D4
    description: After setup the runtime is real — requires_tessdata mapping
      test (rotation-270 page, Arial Vietnamese glyph read by the bundled
      Tesseract with the installed tessdata_fast, bbox mapped into
      unrotated_mediabox near the vector word) now RUNS and passes; full suite
      443 passed / 0 failed / 0 skipped; tests/golden/ byte-untouched
    requirement: PDF-08
    verification:
      - kind: integration
        ref: tests/test_ocr_runtime.py#test_ocr_mapping_unrotated_rotation270
        status: pass
      - kind: other
        ref: "uv run pytest -q -> 443 passed, 0 failed, 0 skipped; git diff
          --stat tests/golden/ empty"
        status: pass
    human_judgment: false
  - id: D5
    description: D-12 trial invitation only — the confirm envelope carries the
      ocr_trial checkpoint (pick a small kept region and run
      culvert --ocr-propose); no page, file or run was auto-picked after setup
    requirement: PDF-08
    verification:
      - kind: other
        ref: "executor-run: confirm envelope checkpoints == [{gate: ocr_trial,
          action: pick a small kept region and run culvert --ocr-propose}]"
        status: pass
    human_judgment: false
  - id: D6
    description: Live OCR quality on a REAL scanned BOQ table (word-grouping
      quality beyond synthetic fixtures, RESEARCH A4) is still unmeasured — the
      D-12 trial is invited, not performed; the rotated-page render bug found
      by the first real run (see Deviations) shows why the trial matters
    verification: []
    human_judgment: true
    rationale: "Real-scan grouping quality needs an engineer-picked region and
      human review of the side-by-side previews — the D-12 invite stands; no
      region was auto-picked by design"

# Metrics
duration: 20min active (2h03m wall including the blocking-human checkpoint wait)
completed: 2026-09-14
status: complete
---

# Phase 10 Plan 04: Permissioned Per-User Tessdata Setup (PDF-08 close) Summary

**A permission-gated `ocr_setup` (dry-run + confirm) that installed official tesseract-ocr/tessdata_fast vie/eng data into `%LOCALAPPDATA%/kcs-tool/tessdata` with sha256 provenance after explicit human approval — scan ops stay install-free, PDF-08 closed, and the first real rotated-page OCR run exposed and fixed a sideways-render bug in the clip-OCR path.**

## Performance

- **Duration:** ~20 min active (2h03m wall including the blocking-human checkpoint wait)
- **Started:** 2026-09-14T06:11:59Z (Task 1) / resumed 2026-09-14T08:04Z (Task 2 after approval)
- **Completed:** 2026-09-14T08:14Z
- **Tasks:** 2/2
- **Files modified:** 6 (4 src + 2 test) + 2 planning evidence records

## Accomplishments
- `kcs_core.ocrimg.ocr_setup` + `TESSDATA_FAST`: the D-09..D-12 permissioned install-support path — dry-run (no network, no writes) lists the per-user dest, the two official `tesseract-ocr/tessdata_fast/main` URLs, dest paths and an `ocr_setup` checkpoint; confirm=True fetches ONLY `vie.traineddata` + `eng.traineddata` (fetch-all-then-write, empty payloads refused), writes `ocr.json` provenance beside the dest, re-runs `ocr_status`, and carries the `ocr_trial` invite checkpoint (D-12).
- All three drivers over one op: `op_ocr_setup` envelope; CLI `kcs ocr --setup [--confirm]` on the `p_ocr` exclusive group (full envelope print, same contract as `--status`); MCP typed `ocr_setup`; INTEGRATE_TOOLS updated with normalized op/MCP envelope-equality parity.
- The real download ran ONCE with user approval at the `gate="blocking-human"` checkpoint: 531,275 B `vie.traineddata` (sha256 79df64ca…) and 4,113,088 B `eng.traineddata` (sha256 7d4322bd…) into `C:\Users\ngleh\AppData\Local\kcs-tool\tessdata`; `ocr.json` records url/tag/size/sha256/checked_at; `ocr_status` now reports both languages with a passing engine smoke. No installer, no setx, no admin, no drawing bytes left the machine.
- **[Rule 1] Rotated-page OCR fixed before it could lie:** the first real run of the rotated-page path (skipped until tessdata existed) rendered clips SIDEWAYS via the pymupdf `remove_rotation` formula and returned glyph garbage; `_clip_raster` now uses a `set_rotation(0)` work copy so the clip renders upright in unrotated_mediabox space, the derotation back-matrix is gone, and the pinned `requires_tessdata` mapping test passes against the real engine.
- Requirements **PDF-08 marked complete** (10-04 is the last declaring plan) — Phase 10 is now 4/4 plans complete with PDF-07/PDF-08/PDF-09 all closed.

## Task Commits

1. **Task 1 RED: pin op_ocr_setup(confirm/tessdata_dir) contract + MCP parity** - `9c5e024` (test; `check tdd-red-evidence` verdict RED_EVIDENCE_OK, 5/5 target tests failed)
2. **Task 1 GREEN: permissioned per-user ocr_setup dry-run + confirm (D-09..D-12)** - `1d909c2` (feat)
3. **Task 2 fix: rotated-page clip OCR rendered sideways — set_rotation(0) work copy** - `9cd7a07` (fix; RED evidence 10-04-red-mapping-fix.json verdict RED_EVIDENCE_OK)

**Plan metadata:** see the docs commit (this SUMMARY + STATE + ROADMAP + REQUIREMENTS).

_Task 2 itself (the approved live download) is a machine action — the written assets live under `%LOCALAPPDATA%/kcs-tool/` outside the repo, so it has no repo diff; its evidence is the on-disk `ocr.json` and the passing `requires_tessdata` run._

## Files Created/Modified
- `src/kcs_core/ocrimg.py` — `TESSDATA_FAST` table + `TESSDATA_FAST_SOURCE`/`_TAG`, `ocr_setup(confirm, tessdata_dir)` (dry-run dict / confirmed download + provenance + ocr_status re-run, D-11 stops on mkdir/probe/write), `_clip_raster` corrected to a `set_rotation(0)` work copy, `ocr_region_words` ratio-only mapping (derotation back-matrix removed), docstrings updated to the probed truth
- `src/kcs_core/ops.py` — `op_ocr_setup` (ok + `ocr_setup` checkpoint on dry-run; ok + `ocr_trial` checkpoint + ocr_status data on confirm; OcrError/OSError → named error envelope)
- `src/kcs_cli/main.py` — `--setup` (exclusive group, beside `--status`) + `--confirm` flags; `_cmd_ocr` dispatch with the full-envelope print contract
- `src/kcs_mcp/server.py` — typed `ocr_setup` tool over the same op
- `tests/test_ocr_runtime.py` — the three Wave-0 setup names re-pinned to the plan contract, new `test_ocr_setup_unwritable_dest_stops`, mapping-test mechanism assertion updated to the corrected transform
- `tests/test_kcs_mcp.py` — INTEGRATE_TOOLS `ocr_setup`, `test_parity_ocr_setup`
- `.planning/.../10-04-red-task1.json`, `10-04-red-mapping-fix.json` — RED evidence records (both verdict RED_EVIDENCE_OK)

## Decisions Made
- `op_ocr_setup(confirm: bool = False, tessdata_dir=None)` is the pinned signature; ocr.json lives beside the tessdata dir (`parent / ocr.json`) per the plan interfaces — the 10-01 Wave-0 draft bodies (`root=`, `dry_run=`, an `ops._download_traineddata` hook) were re-pinned to this contract in the RED commit rather than implementing the draft shape.
- Fetch-all-then-write: both payloads are downloaded and refuse-empty checked before any byte is written, so the two language files land together or not at all.
- The D-11 stop covers mkdir, the write-probe and the write loop — any OSError becomes a named error naming the dest and "do not elevate", with no fallback path anywhere in the code.
- Rotated-page rendering: `set_rotation(0)` (rotation forced, NOT baked) instead of `remove_rotation` — probed 2026-09-14 that `remove_rotation` renders the VIEW orientation (sideways for unrotated-upright text; OCR read `'fo)o'`, `'Im)'` fragments) while `set_rotation(0)` renders the clip upright and legible; consequence: OCR page-points are already in unrotated space, so the `derotation_matrix` back-mapping is deleted rather than composed with a wrong-space render.
- The real download was performed exactly once, only after the human approved at the blocking-human checkpoint; "skip" was offered with its honest consequence (PDF-08 missing-component errors stay) and not taken.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Rotated-page clip OCR rendered sideways (glyph garbage)**
- **Found during:** Task 2 verification (first real run of `test_ocr_mapping_unrotated_rotation270` — skipped until the approved tessdata install made it runnable)
- **Issue:** `_clip_raster` used the pymupdf `remove_rotation` partial-OCR formula; probed on the real page it renders the VIEW orientation — "Đường kính 400" rasterized vertically (probe_current.png), OCR returned 10 glyph fragments (`'fo)o'`, `'='`, `'Im)'…`) with correct geometry but unreadable text. The path had never executed end-to-end (no tessdata on this machine before this plan).
- **Fix:** `_clip_raster` rotated branch renders a single-page work copy with `set_rotation(0)` (rotation forced, not baked) and the clip rect unchanged, so the raster is in unrotated_mediabox space and upright; `ocr_region_words` maps OCR page-points by ratio directly into unrotated space and the derotation back-matrix is removed; the chain records the honest mechanism.
- **Files modified:** src/kcs_core/ocrimg.py, tests/test_ocr_runtime.py (mechanism assertion)
- **Verification:** RED evidence recorded first (10-04-red-mapping-fix.json, verdict RED_EVIDENCE_OK — test failed on the "400" assertion with the real engine); after the fix the mapping test passes against real vie+eng OCR, full suite 443 passed / 0 failed / 0 skipped
- **Committed in:** 9cd7a07

---

**Total deviations:** 1 auto-fixed (Rule 1) + 2 plan-shape adjustments (Wave-0 setup bodies re-pinned to the plan's `confirm`/`tessdata_dir` interfaces — forced by the plan's `<interfaces>` block; USER-SETUP.md not generated because the plan's single `user_setup` item was executed in-session via the approved checkpoint, leaving no remaining external step — documented here instead of an Incomplete file).
**Impact on plan:** No scope creep; the Rule 1 fix was required for the pinned `requires_tessdata` contract to pass on the real engine and keeps vector-rotation-tag pages (the probe-verified corpus) readable.

## Issues Encountered
- Git Bash `ls`/`cat` could not see `%LOCALAPPDATA%/kcs-tool/` (Bash-tool view quirk) while every `uv run` Python process sees the real files with correct sizes; all functional verification therefore ran through Python (the OCR engine's own runtime), which is the authority that matters — `ocr.json` and both traineddata files are confirmed present with sha256 via Python and by the passing `requires_tessdata` test.
- The TDD RED-evidence checker parses node-TAP only; both RED records went through the mechanical pytest→TAP adapter from 10-03 (real pytest exit codes and failing names, nothing invented).
- `state advance-plan`/`update-progress` were skipped per the documented regression history (three counter regressions in Waves 1-3); STATE.md was hand-edited to truthful disk state and verified against the plan/summary counts.
- Pre-existing ruff E741 (`tests/test_kcs_mcp.py:661`, `_pdf_pick`) predates this plan and stays out of scope (deferred in 10-03).

## Known Stubs

None - no stubs, placeholders or skipped tests were introduced. The former by-design skip (`requires_tessdata` mapping test) now runs and passes.

## User Setup Required

None remaining — the plan's `user_setup` item (allow `ocr --setup --confirm` to download the two tessdata_fast files) was executed in this session with explicit user approval at the blocking-human checkpoint. Per-user state now on disk: `C:\Users\ngleh\AppData\Local\kcs-tool\tessdata\{vie,eng}.traineddata` + `ocr.json` provenance; `kcs ocr --status` reports ready with a passing smoke. The only open human action is the invited (never auto-started) D-12 trial: pick a small kept region and run `kcs culvert --ocr-propose`.

## Next Phase Readiness
- Phase 10 is COMPLETE (4/4 plans): OCR runtime diagnostic + guard (10-01), light pass/uncertainty/switch-ask (10-02), OCR grids + extractor_original + raster issue queue (10-03), and permissioned setup with the runtime now actually installed (10-04). PDF-07/PDF-08/PDF-09 all closed.
- Ready for Phase 11 (Culvert Takeoff): method=ocr proposals/grids and the issues queue are populated by approved flows only; the real-scan OCR trial (D-12) and live word-grouping quality on a real BOQ raster (10-03 D9 carryover) remain engineer-judgment items for the AGY E2E work, now unblocked by the installed runtime.
- Blockers: none from this plan. tests/golden/ byte-untouched across all three commits.

## Self-Check: PASSED

- All 6 key files exist on disk; SUMMARY committed
- All 3 task commits found in git log (9c5e024 RED, 1d909c2 GREEN, 9cd7a07 fix)
- Acceptance greps: `def ocr_setup` (ocrimg.py), `def op_ocr_setup` (ops.py), `--setup` (main.py), `def ocr_setup` (server.py) — all present
- Machine state verified via Python (the engine's runtime): ocr.json parses with 2 recorded files, both traineddata files exist in the dest
- `git diff fbb281c..HEAD -- tests/golden/` = 0 bytes
- Final regression: 443 passed, 0 failed, 0 skipped (9cd7a07)

---
*Phase: 10-clear-scan-ocr-and-uncertainty*
*Completed: 2026-09-14*