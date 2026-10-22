---
phase: quick-261022-0sx
plan: "01"
subsystem: autolisp-gui
tags: [autolisp, dcl, centerline, calibration, native-zone, offline-check]
requires: []
provides:
  - "Text TK sample row with its own guide-minus-Text-TK X calibration"
  - "Shared station-to-guide resolver keyed by both calibrations and local Text TK anchors"
  - "Operation-local native selection membership (ssget C + ssmemb) for every Vẽ hình scan"
  - "Zone-and-station-circle intersection for GIUAK98, BIENK98, DANHCAP and CPDG"
  - "Independent clear/restart/rollback lifecycle for the two calibrations"
affects:
  - autolisp/hoang_566.dcl
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
tech-stack:
  added: []
  patterns:
    - "existing data-only H566_GUI_SETTINGS_V1 snapshot"
    - "existing bounded host evaluator"
    - "operation-local dynamic zone binding"
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
decisions:
  - "Add *CPDG-TK-OFF* alongside *CPDG-OFF*; neither offset is derived from the other."
  - "Resolve one station row as (center guide identity) in cp-st-dongs and keep cp-st-cens as the center-only projection."
  - "Capture the native crossing selection once in gui-op and gate shared scans with one ssmemb predicate; outside a GUI operation the predicate is unrestricted."
  - "Require two independent relationships (station offset and Text TK offset) plus a positive station circle before accepting a guide; missing or ambiguous evidence refuses drawing."
  - 'Store only ("cpg-tk-off" number|nil) and the Text TK layer list; never persist ENAMEs, sample text or selection sets.'
requirements-completed: [QUICK-261022-0sx-01, QUICK-261022-0sx-02]
coverage:
  - id: D1
    description: "Text TK picker, independent signed Dóng-Text TK distance, and persistence"
    requirement: QUICK-261022-0sx-01
    verification:
      - kind: unit
        ref: "scripts/check_kl_export.py (Text TK picker/dx, snapshot save/load, per-field clear matrix)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Guide resolution from both calibrations and local Text TK anchors"
    requirement: QUICK-261022-0sx-01
    verification:
      - kind: unit
        ref: "scripts/check_kl_export.py (tk_site GIUAK98 end-to-end, zone exclusion, ambiguity refusal)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Every Vẽ hình scan intersects native zone membership with station circles"
    requirement: QUICK-261022-0sx-02
    verification:
      - kind: unit
        ref: "scripts/check_kl_export.py (bc-records/kg-text-xs membership, cp-k98-only-in-circles, empty-zone refusal)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Real AutoCAD/DCL selection, EXTEND, BOUNDARY and restart behavior"
    requirement: QUICK-261022-0sx-02
    verification: []
    human_judgment: true
    rationale: "Headless stubs cannot prove native ssget C membership, EXTEND tokens, -BOUNDARY sets or DCL layout in a live drawing; host UAT was not performed and remains a manual user decision."
metrics:
  duration: "n/a (uncommitted execution; no commit timeline)"
  completed: 2026-10-22
actuals:
  tokens: 17800
  tasks: 3
  commits: 0
status: complete
---

# Quick 261022-0sx: AutoLISP Text TK centerline calibration and zone-bound scans Summary

Added an independent Text TK sample and signed Dóng-Text TK calibration, resolved centerline guides from both offsets plus local TK anchors, and restricted all four Vẽ hình operations to the captured native selection intersected with per-station circles. Both required offline checks and the whitespace check pass; host UAT was not performed and nothing was staged or committed.

## Tasks

1. **Text TK picker and independent calibration** — `station_gui` now has Text TK Chọn/Xóa (`f_texttk`/`c_texttk`, `v_texttk`) and a separate read-only `v_dx_tk` row. `cpg-pick` accepts a `"tk"` role (any TEXT/MTEXT via `kg-text-x`), `cpg-tk-offset`/`cpg-tk-off` reuse `cpg-offset` on the two live samples, and `gui-snap-save/ok/load` persist `("cpg-tk-off" number|nil)` plus the Text TK layer. A live reference sample may supply the scalar but is never admitted as a scanned candidate.
2. **Shared guide resolver and zone-bound operations** — `cp-st-dongs` returns `(center actual-guide-entity)` rows, bounding candidate guides to the native zone AND station label's positive-radius circle and requiring the measured signed guide-minus-TK relationship within 1e-6; reference TK labels remain zone-bound but may lie outside that circle. `cp-st-cens` projects centers only. `gui-op` captures the native selection with `ssget "C"` (no filter) into dynamic `*GUI-ZONE*`; `gui-zone-has` gates `bc-gather`, `bc-records`, `kg-text-xs`, the DANHCAP direct loop and the resolver's text/TK scans. CPDG filters gathered source/wall records through `cp-k98-only-in-circles` before walls, cells, old results, U jobs and `-BOUNDARY` sets. Standalone GIUAK98/CPDGX/BOCAT paths are unchanged because membership is unrestricted when no GUI operation is active.
3. **Lifecycle and refusal** — changing/clearing Lý trình invalidates only `*CPDG-OFF*`, Text TK only `*CPDG-TK-OFF*`, Dóng TK both; clear-all snapshots/restores both, and a failed store restores every value. Legacy snapshots clear the new owned fields, migration removes a stale Text TK row and clears the TK relationship, and all command `*error*` handlers discard the operation-local zone. Missing or ambiguous guide evidence refuses before geometry creation.

## Changes

- `autolisp/hoang_566.dcl`: Text TK row, `v_dx_tk` read-only row, unambiguous `Dóng - lý trình` label.
- `autolisp/hoang_566.lsp`: `gui-common-keys`/`gui-text-keys`, `gui-field-pick`, `gui-tk-dx`/`gui-tk-dx-text`, `cpg-tk-offset`/`cpg-tk-off`, `gui-clear-field`/`gui-clear-all`, `gui-snap-save/ok/load`, `gui-mig-apply`, `station-gui-actions/fill`, `gui-zone-has`, `gui-op`, `bc-gather`/`bc-records`, `kg-text-xs`, `cp-st-tk-hit`/`cp-st-dongs`/`cp-st-cens`, `cp-k98-only-in-circles`, `c:GIUAK98`, `c:DANHCAP`, `c:CPDG`, `c:BIENK98` wiring.
- `scripts/check_kl_export.py`: real-defun helpers/globals for the new functions, native `ssmemb`, filter-less `ssget "C"`, updated UI/persistence/source-wiring assertions, and focused `tk_site` regressions (picker, GUI GIUAK98 end-to-end, zone/radius exclusion, ambiguity refusal, restart/legacy snapshot, per-field and failed clear-all rollback, empty capture, membership filtering).

## Verification

Executed from `D:/cty566/kcs-tool` on the live working tree:

```
PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python -X utf8 scripts/check_kl_export.py
PASS: real LT/CPDGX defuns with host stubs: ... (exit 0)
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and no drawing or live entity was read

PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python -X utf8 scripts/check_low_line.py
PASS: real low-line defuns: ... (exit 0)

git diff --check HEAD -- autolisp/hoang_566.lsp autolisp/hoang_566.dcl scripts/check_kl_export.py
(exit 0)
```

Orchestrator reran both passing scripts after final corrections and extended regressions. LSP has a single BOM and 7461 LF / 7461 CRLF; DCL has a single BOM and 340 LF / 340 CRLF.

Additional command:

```
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 uv run --no-sync python -X utf8 -m pytest -q -m "not requires_excel and not requires_tessdata"
602 passed, 9 deselected, 8 warnings in 35.77s
```

The deselected cases require Excel or tessdata. Warnings concern openpyxl WMF support and ZipFile cleanup; no failing test. The worktree diff also includes pre-existing edits and is not task-only attribution.

Baseline unrelated failure, unchanged and not claimed as PASS:

```
PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
FAIL: missing defuns: cp-gui-seed, cp-gui-rows (exit 1)
```

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] GUI GIUAK98 passed a layer string to a list-only resolver**
- **Found during:** Task 1 verification
- **Issue:** `cp-st-dongs` feeds `dlay`/`tlay` to `bc-records`/`bc-lay-str`, which `foreach` over a layer list. The new GUI branch passed `lay`/`tlay` strings, raising `foreach requires a list`.
- **Fix:** Pass `(list lay)` and `(if tlay (list tlay))` at that single call site; standalone string handling for `flt` is untouched.
- **Files modified:** `autolisp/hoang_566.lsp`
- **Verification:** `scripts/check_kl_export.py` GUI GIUAK98 case copies exactly two guides and leaves all sources frozen.
- **Commit:** none (uncommitted by instruction)

### Plan wording differences

- The plan asked missing/ambiguous matches to "report the affected station"; implementation refuses with the generic GUI message `Chưa đủ Text TK, bán kính hoặc dóng tim xác định trong vùng chọn. dóng TK dừng.` rather than naming each station. The fail-closed behavior (no geometry created) is what the headless test asserts.
- `cp-st-cens` now delegates to `cp-st-dongs` instead of owning a separate drawing-wide gather, as specified.
- Legacy migration always clears `*CPDG-TK-OFF*` and drops the Text TK row, because accepting an old guide selection cannot invent a TK relationship.

### Final acceptance corrections

- Made the existing `sslength` host stub reject nil like AutoCAD. This reproduced a new refusal-path failure: GUI GIUAK98 had no scan selection but its empty-result message called `sslength nil`. Guarded that count; the strict stub and refusal regressions now pass.
- Declared `*GUI-ZONE*` local to `gui-op` so native stack unwind drops the captured set. The existing evaluator wrapper now restores locals in `finally`; a real command-dispatch exception asserts no zone leak. Added missing loop-variable locals to the shared resolver.
- Preserved the existing `kg-keep` spacing-derived station tolerance by qualifying all guide X values together, not a single-guide list (which silently tightened tolerance to 0.001). A regression failed before the correction and passes with ±4/zero Text TK offsets, differing Text TK/station Y, and two same-X sections.
- Exercised both real CPDG and BIENK98 bodies with an in-radius frontage U and wall excluded from native zone membership, plus a selected U outside the station circle. Asserted excluded identities never reach CPDG records/wall sets, expected K98 outputs remain unchanged, and all sources are frozen.

**Impact on plan:** No scope creep. The refusal message remains less diagnostic than planned; host acceptance remains unperformed.

## Issues Encountered

- The pre-existing standalone `check_cpdg_boundary.py` main still fails on retired `cp-gui-seed`/`cp-gui-rows`; it is out of scope and was not repaired.
- No AutoCAD, DWG, DCL dialog, MCP or GUI host was started. Host UAT (native selection, EXTEND, -BOUNDARY, DCL layout) is unperformed and remains a manual gate.

## Limitations

- All evidence is bounded-evaluator/headless with synthetic host stubs; real native command behavior is unverified.
- Pre-existing dirty work in `autolisp/hoang_566.lsp`, `autolisp/hoang_566.dcl`, `scripts/check_kl_export.py`, `.planning/STATE.md`, `.gsd/dispatch-isolation-sentinel.json` and the earlier quick directory was preserved; no reset, stash, checkout, stage, commit or push was run.
- The orchestrator appended this quick task through the schema-backed GSD command, corrected its Commit cell to `uncommitted`, and updated STATE.md activity metadata; prior quick-task records remain intact. ROADMAP.md was not changed.

---
*Quick task: 261022-0sx*
*Completed: 2026-10-22*

## Subsequent native failure report and correction

On 2026-10-22 the user reported that three accepted samples still produced no TK guide. The follow-up [debug session](../../debug/h566-tk-guide-refused.md) removed the radius test from reference TK annotations and stopped a no-guide station from invalidating every valid station. A subsequent wrong-distance duplicate report proved the intermediate drafting-tolerance/nearest rule unsafe; that rule was removed. The current invariant is exact signed guide-minus-TK offset within numerical epsilon 1e-6, independently enforced for every accepted guide. Positive-radius AND native-zone source restrictions and true ambiguity refusal remain mandatory. Both headless checkers passed that correction; native acceptance was not established.

The session was reopened again for a bulk-selection regression: many selected sections produce only one guide although 1–4-section scans work. Offline reproduction proved that station-X slack computed from an unrelated tight guide pair could drop eligible sections, even when that pair was in a remote column at the same Y. The GUI resolver now uses per-candidate nearest-distinct-neighbour spacing instead of a zone/row-wide minimum; standalone `kg-keep` remains unchanged. Shared capture now fits the original crossing zone into view, captures the same native `C` membership, restores the opening view/OSMODE, and refuses an unconfirmed zoom or restore. A documented native visibility limitation motivates this capture change; the user's exact DWG cause is unverified.

The real-defun regressions cover separate-versus-union identities, reversed enumeration, repeated-X/stacked sections, remote same-Y guide pairs, wrong-TK-distance rejection, native visibility via a bounded synthetic model, and exception/nil zoom cleanup. Final parent runs of `check_kl_export.py`, `check_low_line.py` and `git diff --check` passed. Independent Python core suite: 602 passed, 9 deselected, 8 existing warnings (33.25s). Native host UAT remains pending; no host access, staging, commit or push was performed.

### Subsequent bulk feedback: one guide spans several lý trình

The user then reported spanning guides in a large scan. An endpoint-aware fixture reproduced two independent unsafe paths: copying a shared column axis in full for every station and GUI EXTEND using drawing-wide cutting edges. The final GUI implementation limits each new copy before and after EXTEND to its positive-radius Y band, split at neighbouring same-X station midpoints when radii overlap; only pre-existing native-zone curve identities can be cutting edges. EDGEMODE is temporarily disabled/restored, the native selection set is enumerated with ssname/sslength, and EXTEND has both native selection terminators. A copy whose final geometry cannot be bounded is removed; original source entities remain untouched. Standalone behavior, exact signed TK calibration and zone∩radius rules are retained.

Final offline acceptance checks both endpoints for nine copies (six stacked sections plus three columns), overlapping radii, finite/diagonal/outside-zone boundaries, opaque PICKSET semantics, native EXTEND phases, reverse order, source immutability, undo/settings restoration and failure cleanup. `check_kl_export.py`, `check_low_line.py` and `git diff --check` pass. These are synthetic/native-contract tests, not successful acceptance on the user's DWG; host UAT remains pending. See the debug artifact for RED failures and the superseded intermediate fixes. No commit was made.
