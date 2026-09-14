---
phase: 10-clear-scan-ocr-and-uncertainty
plan: 02
subsystem: ocr
tags: [pymupdf, tesseract, ocr, light-pass, uncertainty, culvert-evidence, cli, mcp, pdf09, pdf07]

# Dependency graph
requires:
  - phase: 09-vector-pdf-and-xlsx-evidence
    provides: kept culvert regions (rect_unrotated + preview), proposals store + loader,
      culvert_extract approve/edit gates, verify_sources/require_recorded_source guards,
      unrotated_mediabox locator contract
  - phase: 10-clear-scan-ocr-and-uncertainty (10-01)
    provides: kcs_core.ocrimg (OcrError, require_ocr, ocr_region_words clip-OCR pipeline),
      culvert.propose_fields_ocr pass-1 tracer, op_ocr_status/op_culvert_ocr_propose,
      CLI/MCP wiring, Wave-0 named test bodies for 10-02
provides:
  - ocrimg.light_process_copy + LIGHT_OPS: the whole bounded D-01 menu (grayscale
    render + gamma 1.5) on a pixmap COPY — original never mutated, no deskew/denoise
  - ocr_region_words(light=True): exactly ONE extra pass OCRed on the processed copy,
    ops recorded on the chain (D-02: never a loop)
  - ocrimg.clip_light_pair + write_region_previews: run/culvert/ocr/{region_id}
    .original.pass1.png / .processed.pass2.png / .json sidecar via require_run_artifact
  - propose_fields_ocr(light=): pass-2 readings merged, closed uncertainty reasons
    (pass1_pass2_differ, ocr_char_unclear, missing_unit, source_unclear) — extractor_original
    stays the pass-1 snapshot; no zero-fill, no neighbour copy, no confidence key
  - culvert.propose_ocr_switch + ops.op_culvert_ocr_switch_propose (D-04 ask-first
    vector->OCR: switch.json + checkpoint, no OCR inside the switch, no new approve gate)
  - CLI kcs culvert --ocr-switch; MCP tool culvert_ocr_switch_propose; INTEGRATE_TOOLS updated
affects: [10-03 grids/inventory/side-by-side, 10-04 ocr-setup, phase 11 culvert takeoff
  (reads uncertainty on method=ocr proposals), phase 13 AGY E2E]

# Actuals (#2632) — pairs with the plan's estimate (48000 tokens, 2 tasks, low confidence)
actuals:
  tokens: 6033    # chars/4 over the realized src/ + tests/ diff (24133 diff bytes)
  tasks: 2
  commits: 4      # MEASURED: git rev-list --count 149d9df..HEAD (plan_head_before 149d9df)

# Tech tracking
tech-stack:
  added: []   # zero new packages — pymupdf csGRAY render + Pixmap.gamma_with only
  patterns:
    - "Light pass on a COPY: pymupdf.Pixmap(pix) copy, csGRAY convert when not gray,
       gamma_with(1.5); the op list is the closed LIGHT_OPS tuple recorded verbatim
       on readings[1].config.ops and the sidecar"
    - "Uncertainty is a closed reason-string list on the proposal, never a numeric
       confidence; pass-2 text joins readings[] while raw/value/extractor_original
       stay pass-1 (picking pass-2 is an edit via existing PATCH_KEYS, D-08)"
    - "Ask-first source switch: vector U+FFFD words produce a switch.json + a
       checkpoint pointing at --ocr-propose; the switch op never calls ocr_region_words"

key-files:
  created: []
  modified:
    - src/kcs_core/ocrimg.py
    - src/kcs_core/culvert.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_evidence.py
    - tests/test_kcs_mcp.py
    - tests/test_ocr_runtime.py

key-decisions:
  - "propose_fields_ocr gains an explicit light flag: core default False (the 10-01
     pinned test asserts readings == [pass 1] on a plain call), op_culvert_ocr_propose
     defaults light=True so CLI/MCP always get the D-01 pass — 'always-on single light
     pass' is realized at the driver layer"
  - "Side-by-side names {region_id}.original.pass1.png / .processed.pass2.png (not the
     plan's .pass1.png/.pass2.png): the pinned Wave-0 test requires an artifact path
     containing 'original'; pass1/pass2 tokens kept, the checked culvert/ocr/ pattern
     still matches"
  - "op_culvert_ocr_switch_propose emits the culvert_ocr_switch checkpoint on EVERY kept
     region (the pinned test requires checkpoints on a clean region); data.needed=False
     with no switch.json when no vector word carries U+FFFD"
  - "op_culvert_ocr_propose lists the region's run/culvert/ocr/ artifacts beside the
     proposals AND beside the named error envelope — on this tessdata-less machine the
     error path is the exercised one and the engineer still sees the clips"
  - "Requirements PDF-07/PDF-09 stay open: both are declared by 10-03 too (shared-ID gate)"

patterns-established:
  - "One render path for the clip: _clip_raster context manager (rotation 0 direct /
     rotated single-page work copy) is shared by ocr_region_words and clip_light_pair"
  - "missing_unit is token-level cluster evidence (whitespace-split tokens against a
     closed unit set) — a station token like Km30+087 is never a unit"

requirements-completed: []  # PDF-09 + PDF-07 remain open — shared with 10-03 (shared-ID gate)

coverage:
  - id: D1
    description: D-01 bounded light pass — exactly one light_process_copy on a pixmap
      COPY and exactly one extra OCR pass on that copy (calls counted), ops recorded
      on readings pass 2, never a loop, never a deskew
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_light_pass_once
        status: pass
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_uncertainty_no_zero_no_neighbor
        status: pass
    human_judgment: false
  - id: D2
    description: PDF-09 uncertainty as closed reason strings — pass disagreement is
      recorded, empty stays empty, no 0/ neighbour/ third-reading fill and no
      confidence/probability key anywhere (proposals + ocr/ sidecar)
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_uncertainty_no_zero_no_neighbor
        status: pass
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_no_confidence_key
        status: pass
    human_judgment: false
  - id: D3
    description: D-03 side-by-side run artifacts — original clip PNG beside the
      light-processed copy plus the ops sidecar under run/culvert/ocr/, listed on
      op_culvert_ocr_propose artifacts[] (also beside the named error envelope)
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_side_by_side_artifacts
        status: pass
    human_judgment: false
  - id: D4
    description: D-04 ask-first vector->OCR switch on a KEPT region — ok envelope with
      a culvert_ocr_switch checkpoint pointing at --ocr-propose, data.needed False on a
      clean region, no OCR run and no method-ocr proposal written by the switch op
    requirement: PDF-09
    verification:
      - kind: unit
        ref: tests/test_culvert_evidence.py#test_ocr_d04_switch_asks_first
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_parity_culvert_ocr_switch_propose
        status: pass
    human_judgment: false
  - id: D5
    description: The mojibake-positive switch branch — real vector words containing
      U+FFFD produce run/culvert/ocr/{region_id}.switch.json (method_from vector,
      method_to ocr, offending words kept as evidence)
    verification: []
    human_judgment: true
    rationale: "No automated fixture in the repo produces an unmapped-CID (U+FFFD) vector
      word, so the switch.json write branch is unproven by tests; the verifier must
      exercise it on a real mojibake page (needs a real CID-broken PDF, consistent with
      the 10-VALIDATION scan UAT items)"
  - id: D6
    description: Adapter parity and typed tool surface — CLI --ocr-switch and MCP
      culvert_ocr_switch_propose call one shared op; INTEGRATE_TOOLS updated with the
      new name; no new approve gate anywhere
    requirement: PDF-07
    verification:
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher
        status: pass
      - kind: unit
        ref: tests/test_kcs_mcp.py#test_parity_culvert_ocr_switch_propose
        status: pass
      - kind: manual_procedural
        ref: "CLI smoke (executor-run): kcs culvert --ocr-switch --run <tmp run>
          --region-id <kept> exited 0 with the render_envelope contract (no artifacts
          on a clean region -> no stdout lines)"
        status: pass
    human_judgment: false
  - id: D7
    description: Regression — existing suite stays green except the by-design RED
      Wave-0 bodies owned by 10-03 (4 grid/inventory names) and 10-04 (3 setup names);
      tests/golden/ byte-untouched
    verification:
      - kind: other
        ref: "uv run pytest tests/test_culvert_evidence.py -q -> 47 passed, 4 failed
          (grid/inventory names only)"
        status: pass
      - kind: other
        ref: "uv run pytest tests/test_ocr_runtime.py -q -> 5 passed, 3 failed (setup
          names, op_ocr_setup lands in 10-04), 1 skipped (requires_tessdata)"
        status: pass
      - kind: other
        ref: "uv run pytest --ignore=tests/test_ocr_runtime.py
          --ignore=tests/test_culvert_evidence.py -q -> 379 passed, exit 0"
        status: pass
      - kind: other
        ref: "git diff --stat tests/golden/ empty at both task commits"
        status: pass
    human_judgment: false

# Metrics
duration: 26min
completed: 2026-09-14
status: complete
---

# Phase 10 Plan 02: Light Pass, Uncertainty and the D-04 Vector→OCR Switch Ask Summary

**One bounded light pass (grayscale + gamma 1.5 on a pixmap copy) with pass-2 readings and closed uncertainty reason strings, original/processed clip PNGs under run/culvert/ocr/, and a D-04 ask-first vector→OCR switch that shows mojibake and waits — never a zero-fill, a neighbour copy, a fabricated confidence, or an automatic fallback.**

## Performance

- **Duration:** 26 min
- **Started:** 2026-09-14T05:12Z (approx; first commit 05:24Z)
- **Completed:** 2026-09-14T05:38Z
- **Tasks:** 2/2
- **Files modified:** 8

## Accomplishments
- `ocrimg` light-pass machinery: `LIGHT_OPS` (grayscale, gamma_1_5), `light_process_copy` (copy + csGRAY + gamma_with(1.5), original never mutated), a shared `_clip_raster` context manager, `ocr_region_words(light=True)` running exactly ONE extra pass on the processed copy, `clip_light_pair` and `write_region_previews` writing the D-03 original/processed PNG pair plus the ops sidecar via `require_run_artifact` after a `_valid_section_name` check.
- `propose_fields_ocr(light=)`: pass-2 text joins `readings[]` with recorded ops; disagreement, U+FFFD, missing-unit and empty-second-pass become the closed `uncertainty[]` reasons — `extractor_original` stays the pass-1 snapshot, empty stays empty, no confidence key (T-10-05/T-10-04).
- `propose_ocr_switch` + `op_culvert_ocr_switch_propose`: kept-region gate, vector words fully inside `rect_unrotated` scanned for chr(0xFFFD), switch record written only when mojibake exists, checkpoint `culvert_ocr_switch` action `run culvert --ocr-propose` — no OCR inside the switch, no write_approvals, not a new approve gate (T-10-D04).
- Wiring: CLI `kcs culvert --ocr-switch --region-id` and MCP tool `culvert_ocr_switch_propose` (driver="mcp") over the same op; INTEGRATE_TOOLS + `test_parity_culvert_ocr_switch_propose` (normalized full-envelope equality); `op_culvert_ocr_propose` lists the region's ocr/ artifacts on ok and error envelopes.

## Task Commits

Each task was committed atomically (RED bodies were committed in 10-01's Wave 0 `3be7563`):

1. **Fix: 10-01 test bug (Rule 1, pre-task)** - `a3f8a1c` (fix)
2. **Task 1: Light pass, readings, uncertainty, side-by-side PNGs** - `d671a52` (feat; RED was 10-01's Wave-0 commit)
3. **Task 2 RED: parity test for the switch tool** - `191b725` (test)
4. **Task 2: D-04 switch ask + CLI/MCP wiring** - `0b82e92` (feat)

## Files Created/Modified
- `src/kcs_core/ocrimg.py` — LIGHT_OPS, light_process_copy, _clip_raster, _ocr_words split, clip_light_pair, write_region_previews, light flag on ocr_region_words
- `src/kcs_core/culvert.py` — closed uncertainty reasons + _has_unit_token, propose_fields_ocr light merge, _ocr_artifact_path, propose_ocr_switch
- `src/kcs_core/ops.py` — _ocr_region_artifacts, op_culvert_ocr_propose light/artifacts, op_culvert_ocr_switch_propose
- `src/kcs_cli/main.py` — `--ocr-switch` flag + routing, --ocr-propose help text
- `src/kcs_mcp/server.py` — `culvert_ocr_switch_propose` typed tool
- `tests/test_culvert_evidence.py` — fixed `test_ocr_no_confidence_key` body (key-level check + sidecar)
- `tests/test_kcs_mcp.py` — INTEGRATE_TOOLS + `test_parity_culvert_ocr_switch_propose`
- `tests/test_ocr_runtime.py` — dropped the nonexistent `subprocess.run_piped` sentinel

## Decisions Made
- `light` is explicit on the core (`propose_fields_ocr(..., light=False)` default) and always-on at the op layer (`op_culvert_ocr_propose` light=True): the 10-01 pinned test `test_ocr_proposal_method_extractor_original` asserts `readings == [pass 1]` on a plain core call, so the plan's "always exactly one light pass" is realized for CLI/MCP drivers while the core contract from 10-01 stays byte-stable.
- Side-by-side filenames carry both tokens: `{region_id}.original.pass1.png` / `{region_id}.processed.pass2.png` — the pinned `test_ocr_side_by_side_artifacts` requires an artifact path containing "original", which the plan's plain `.pass1.png` naming could never satisfy.
- `op_culvert_ocr_switch_propose` emits the checkpoint on every kept region (clean region → `data.needed=false`, no switch.json, no OCR): the pinned `test_ocr_d04_switch_asks_first` asserts non-empty checkpoints on a region without mojibake, so "checkpoint only when words found" was not implementable without breaking the Wave-0 contract.
- Uncertainty computes from observed readings on every light run; `source_unclear` only when a light pass ran and returned zero words (absence of a second pass is not evidence of an unclear source).
- `missing_unit` is token-level and cluster-wide (any observed word carries a unit → no flag in that region); `column_alignment` waits for the 10-03 grid plan per the plan's closed-reason list.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `test_ocr_no_confidence_key` could never pass**
- **Found during:** Task 1 (RED capture)
- **Issue:** The Wave-0 body asserted `"confidence" not in json.dumps(record)` — a substring check that matches "confidence" inside the pytest tmp dir name (`test_ocr_no_confidence_key0`) embedded in `locator.source`; the assertion was unsatisfiable under pytest's tmp_path naming.
- **Fix:** Key-level recursive check (no key named confidence/probability), exactly the plan's stated behavior ("json of the proposal and the ocr/{region}.json sidecar have no key named confidence or probability"), extended to the sidecar written by a light run.
- **Files modified:** tests/test_culvert_evidence.py
- **Verification:** test green; still fails if any confidence/probability key appears in a proposal or the sidecar
- **Committed in:** d671a52 (part of Task 1)

**2. [Rule 1 - Bug] `test_ocr_scan_op_no_install` (10-01 Wave-0) monkeypatched a nonexistent attribute**
- **Found during:** Task 1 precondition check (working tree carried the uncommitted fix)
- **Issue:** `monkeypatch.setattr(subprocess, "run_piped", ...)` raises AttributeError — stdlib subprocess has no `run_piped` — so the 10-01 test failed at HEAD.
- **Fix:** Committed the working-tree fix (drop `run_piped`; the five real entry points stay sentinel-guarded).
- **Files modified:** tests/test_ocr_runtime.py
- **Verification:** tests/test_ocr_runtime.py now 5 passed / 3 failed (by-design 10-04 setup RED) / 1 skipped
- **Committed in:** a3f8a1c

---

**Total deviations:** 2 auto-fixed (both Rule 1 test bugs) + 3 plan-shape adjustments (light flag layering, side-by-side naming, always-on checkpoint — each forced by a pinned Wave-0 test contract, documented under Decisions Made).
**Impact on plan:** No scope creep; all adjustments required to green the pinned Wave-0 contracts while implementing the plan's behavior.

## Issues Encountered
- This machine still has no tessdata, so `op_culvert_ocr_propose` exercises its named-error path here; the light-pass OCR on a real scan (and the legibility of the original/processed pair on a faint scan) waits for the 10-04 per-user setup and the `requires_tessdata` tests. The side-by-side PNG rendering itself is proven (tests render real pixmaps).
- `state advance-plan` could not read the plan position from the hand-maintained STATE.md ("Current Plan: 2" without a "Total Plans in Phase" line) — inserted `Total Plans in Phase: 4` before re-running.
- Pre-existing ruff E741 (`culvert.py:1382`, shifted from :1212; `test_kcs_mcp.py` :600) stays out of scope in deferred-items.md.

## User Setup Required

None - no external service configuration required for this plan. (Installing vie/eng traineddata remains the 10-04 `kcs ocr --setup` flow with its own permission checkpoint.)

## Next Phase Readiness
- Ready for 10-03 (grids): `write_region_previews`/`clip_light_pair` are reusable as-is for the OCR grid side-by-side sheet; the closed-reason list leaves `column_alignment` to 10-03; the four grid/inventory Wave-0 names remain RED exactly as handed over (47 passed / 4 failed in tests/test_culvert_evidence.py).
- Ready for 10-04 (setup): the 3 setup RED names unchanged; `op_culvert_ocr_propose`'s error envelope is the shape the setup flow unblocks.
- Blockers: none. tests/golden/ byte-untouched across all four commits.

## Self-Check: PASSED

- All 6 key files exist on disk; SUMMARY committed
- All 5 commits found in git log (a3f8a1c, d671a52, 191b725, 0b82e92, 15d692c)
- Acceptance greps: `light_process_copy` (ocrimg), `propose_ocr_switch` (culvert), `def culvert_ocr_switch_propose` (server), `culvert_ocr_switch_propose` in INTEGRATE_TOOLS + parity test — all present
- `git diff 149d9df..HEAD -- tests/golden/` empty

---
*Phase: 10-clear-scan-ocr-and-uncertainty*
*Completed: 2026-09-14*