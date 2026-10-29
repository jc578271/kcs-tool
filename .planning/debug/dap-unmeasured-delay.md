---
status: awaiting_human_verify
trigger: "vẫn hơi chậm, tôi đếm được tầm 20s"
created: 2026-10-29
updated: 2026-10-29
native_uat: pending
---

## Current Focus

hypothesis: CONFIRMED by the requested native log and by source: `DAP/gom-net` = 14.172 s of `DAP/tong` = 14.813 s (~96%) is `bc-gather`, which inside a captured GUI run performed a drawing-wide `ssget "X"` over every source-type entity on every visible layer and then called `ssmemb` against `*GUI-ZONE*` for each candidate, discarding all off-zone work. The captured zone is already the authoritative source scope.
test: Existing-harness regression `case_dap_gather_captured_zone` counts host operations for the real `cp-bo-run` "DAP" path with 30 off-zone source lines. RED before the patch, GREEN after; plus recorded-set/zone-order equivalence and empty-zone/non-GUI preservation.
expecting: Offline deterministic counts prove the redundant walk is gone; the accepted request, warnings and final drawing are unchanged. Actual native elapsed time, result acceptance and the source warning remain unverified until the next manual H566 run. No speedup is claimed.
next_action: User reloads `autolisp/functions/bocat-records.lsp` through the normal C:/h566 deployment, runs one H566 -> Bo lớp đắp on the same drawing, and returns the complete `[H566 time]` block through `DAP/tong` plus warnings, the accepted outline check and the measured last-click-to-finish seconds.

reasoning_checkpoint:
  hypothesis: "`bc-gather` wastes ~96% of the DAP run because in GUI mode it walks every source-type entity on every visible layer with `ssget \"X\"` and then rejects off-zone candidates one by one with `ssmemb`, although `*GUI-ZONE*` is already the authoritative source scope."
  confirming_evidence:
    - "Native `DAP/gom-net` = 14.172 s of `DAP/tong` = 14.813 s; `gom-net` contains only `cp-cens-box` plus `bc-gather`."
    - "`boundary.lsp:187` calls `(bc-gather cwin nil)`; `bocat-records.lsp:87-90` expands nil to every visible layer and selects the whole drawing."
    - "`bocat-records.lsp:96` calls `gui-zone-has` before any metadata/bbox read, so a GUI run can only accept `*GUI-ZONE*` members."
  falsification_test: "If a GUI run's gather result contains any record whose entity is not in `*GUI-ZONE*`, or if the captured-zone enumeration yields a different accepted seed/BOUNDARY set than the drawing-wide enumeration on the same fixture, this hypothesis is wrong."
  fix_rationale: "The zone is the already-captured authority. Reusing `cp-window-ssget`'s GUI branch re-applies the identical type/visible-layer filter to that set, so accepted records are unchanged while the drawing-wide walk and its per-candidate rejections disappear. Non-GUI callers keep the existing database scan."
  blind_spots: "Native capture order can differ from database order; exact-distance ties between coincident duplicate segments could resolve differently. Harness permutations test the real fixture, not every degenerate drawing. A captured member deleted between capture and gather would now reach h566-read's deliberate safe stop instead of being silently absent from a database scan; the current call graph performs no deletion before any gather."
  candidate_causes:
    - "code: `bc-gather` performs a whole-drawing selection and per-candidate zone rejection in GUI mode."
    - "data: the drawing carries many source-type entities outside the authored window/zone, so that redundant walk is expensive."
    - "environment: native database-walk cost on a 16.8 MB drawing magnifies the redundant scan but is not the defect."
  and_gate: "no — the timing localizes 96% of the run to the gather phase, and that phase's only drawing-wide operation is the redundant `ssget \"X\"`."

## Symptoms

expected: Bo lớp đắp should complete promptly without unnecessary processing; only useful timing and genuine warnings should print.
actual: User estimates about 20 seconds despite a loaded new build with DAP/BOUNDARY reported as 0.016 seconds.
errors: None reported. One Taluy is correctly skipped because its intersection is not below the registered station centre.
timeline: After reloading the quiet-output/native-request-timing patch in the current conversation; the latest log confirms that updated behavior.
reproduction: H566 -> Bo lớp đắp -> two scan-window corners -> process one registered section.

## User evidence (data)

- Capture zoom/selection/restore: 0.016 / 0.015 / 0.016 seconds.
- Marker selection: 772 candidates, 0.094 seconds; names 0.000; raw GetXData 0.062; decode 771 markers 0.016; pairing one record 0.000; registered centre projection 0.015.
- A real insufficient-height Taluy is skipped with a source-identifying warning.
- DAP/BOUNDARY: 0.016 seconds.
- User wall-time estimate: about 20 seconds. No full automatic-run timer exists yet; do not infer CPU/native bottlenecks or speedup from the partial log.

## Evidence

- timestamp: 2026-10-29 (new native log)
  checked: requested native `[H566 time]` block on the same drawing.
  found: `DAP/gom-net` = 14.172 s, `DAP/tong` = 14.813 s (~96%); `doc-ly-trinh` = 0.188, `loc-tuong` = 0.015, `doc-U` = 0.016, `tim-bao` = 0.031, nested `DAP/BOUNDARY` = 0.032 inside `bo` = 0.172, real acceptance = 0.203, restore = 0.016, all other phases zero. The Taluy source warning is unchanged and valid.
  implication: The slow stage is source gathering, not registration, U/bottom resolution, native BOUNDARY, acceptance or restore. `gom-net` contains only `cp-cens-box` (Lisp) and `(bc-gather cwin nil)`.
- checked: `bc-gather` (`autolisp/functions/bocat-records.lsp:84-113`) and all three caller contexts (`bocat.lsp:85,90,112`; `boundary.lsp:187`).
  found: it builds a visible-layer/type filter, runs `(ssget "X" flt)` over the whole drawing, then for every candidate calls `gui-zone-has` (`ssmemb` against `*GUI-ZONE*`) before visibility/bbox. Inside a GUI run `*GUI-ZONE*` is the authoritative capture (`pld.lsp:50-52`), so every off-zone candidate is discarded after the native database walk. `cp-window-ssget` already has a GUI branch that re-applies exact type/layer filters to `*GUI-ZONE*` without a new selection (`region.lsp:66-90`).
  implication: redundant work is proven by source; the minimal fix is to use that existing zone filter only when `*GUI-FROM*` is true, leaving the non-GUI `ssget "X"` path byte-for-byte.
- checked: ordering sensitivity of the gather output (`cp-dap-pt`, `cp-ray-at`, `bc-cells`, `cp-k98-buckets`).
  found: records are consumed in list order; `cp-ray-at` keeps the first of exactly equal distances, so permutation can only matter for coincident/degenerate duplicate geometry. A captured-zone order is the authoritative source order; no handle sort is invented.
  implication: prove accepted seed/BOUNDARY set and final behavior are invariant over zone permutations in the existing harness.
- checked: full `cp-bo-run "DAP"` automatic path and every helper it calls.
  found: the only pre-existing DAP-side clock is the native `-BOUNDARY` request (`DAP/BOUNDARY`). Registration internals (`bat-dau-ghep-cap`, `ghep-cap-va-zone`, `chieu-tam-da-dang-ky`), window/zoom work and marker decoding printed their own intervals; the stage between marker rows and the native request, and the stage after it, printed nothing.
- checked: per-record work after `bc-gather`.
  found: `bc-gather` performs one drawing-wide `ssget "X"` then reads visibility and a bounding box per captured-zone entity; `cp-k98-only-in-circles`, `cp-wall-drop`, `cp-out-recs`, `cp-dap-bottom-recs` and both `cp-dap-items` passes each re-read gathered records. `h566-tail` runs a second drawing-wide `ssget "X"` per call, and `cp-bo-try` plus the real `cp-dap-accept` each call it once per job. These are candidates for the unmeasured time, not yet attributed.
  implication: no existing deterministic counter proves any of this redundant, so no optimization was applied.
- checked: interval semantics available in `h566-perf`.
  found: a label prints the interval since the passed tick and returns the new tick; a singleton list prints an accumulated duration.
  implication: sequential phase labels partition the automatic interval without new timing machinery.
- checked: GUI branch of `bc-gather` after the fix, through the real DAP worker with 30 off-zone sources.
  found: gather performs no `ssget "X"`; it enumerates 7 captured candidates instead of 37 (7 captured plus 30 off-zone) and performs zero reads for off-zone names. Empty zone returns `(nil nil)` without a selection; the non-GUI path still performs one `ssget "X"`.
  implication: the drawing-wide walk and its per-candidate rejection are removed without changing accepted records. This is deterministic work removal, not a measured native speedup.
- checked: accepted DAP outcome before and after, same fixture.
  found: same single `-BOUNDARY` request, seed, source set, warnings and final drawing; the same holds for natural/reversed/rotated captured-zone orders.
  implication: engineering outcome is preserved; the only ordering change is captured order versus database order, which the permutation test covers.

## Resolution

root_cause: The DAP source gather was redundant in GUI runs. `bc-gather` (`autolisp/functions/bocat-records.lsp`, called once by `cp-bo-run` at `actions/boundary.lsp:187`) selected the whole drawing with `(ssget "X" flt)` for every source type on every visible layer, then looped every candidate and called `gui-zone-has` (`ssmemb` against `*GUI-ZONE*`) before any metadata/bbox read. `*GUI-ZONE*` is the authoritative capture, so every off-zone candidate was discarded after the native database walk. The new native log puts `DAP/gom-net` at 14.172 s of `DAP/tong` 14.813 s (~96%); that phase contains only `cp-cens-box` (Lisp) and this gather.
fix: Only the GUI branch of `bc-gather` changed. When `*GUI-FROM*` is true it now re-applies the identical exact type list and visible-layer list to `*GUI-ZONE*` through the existing `cp-window-ssget` GUI branch, which performs no new native selection. The non-GUI branch keeps the original `ssget "X"` filter. The loop and every post-filter are untouched: zone membership, visibility, window meeting, frame-width `bc-keep-p`, output-layer exclusion, result fallback, annotation/type exclusion and drawing-space behaviour. No geometry, seed/station/radius, native tokens, validation, ownership, cleanup or quiet output changed. No speedup is claimed.
verification: RED then GREEN on `case_dap_gather_captured_zone` plus the updated `case_dap_worker_timings`. Full `check_kl_export.py`, `check_low_line.py`, `check_cpdg_boundary.py --layout-only` and `check_kl_export.py --gui-routing-only` all PASS. Native H566 run pending.
files_changed:
  - D:/cty566/kcs-tool/autolisp/functions/bocat-records.lsp
  - D:/cty566/kcs-tool/scripts/check_kl_export.py
  - D:/cty566/kcs-tool/.planning/debug/dap-unmeasured-delay.md

## Instrumentation semantics (source of truth)

- `DAP/tong` interval: starts immediately after the final user input (layer lists, window corners/`box`) and ends after every restore at the end of `cp-bo-run`. Prompt/selection waiting is outside it.
- Each `DAP/<phase>` line is the interval since the previous phase boundary, in this order:
  `doc-ly-trinh`, `gom-net`, `loc-vong-tron`, `loc-tuong-bo`, `chia-o`, `doc-ket-qua-cu`, `doc-U`, `quyen-ket-qua-cu`, `chuan-bi-Undo-va-lop`, then per job `tao-diem`, `chon-vung`, `tim-bao`, `zoom`, `bo`, `kiem-tra-ket-qua`, then `tra-khung-nhin`, `dong-nhom-Undo`, `tong`.
- Nested / non-additive: registration internals are inside `DAP/doc-ly-trinh`; `DAP/BOUNDARY` is inside `DAP/bo`; every phase is inside `DAP/tong`. Never add `DAP/BOUNDARY` to a phase or to the total again, and do not sum a parent with its nested labels.
- Phases repeat per job when one run has several Taluy sections; `DAP/tong` covers the whole run.
- Comments documenting this exist in `autolisp/actions/boundary.lsp` and `autolisp/functions/geometry-boundary.lsp`.

## Test evidence

### Instrumentation pass (unchanged)

- `case_dap_worker_timings` in `scripts/check_kl_export.py`: charges a synthetic clock only at host operations the worker performs; asserts every phase plus total, `DAP/BOUNDARY` nested without double counting, total spanning the automatic run. After this fix its gather-phase expectation is `DAP/gom-net == 0.0`, because the source gather performs no drawing-wide selection. GREEN.

### Fix pass: RED -> GREEN

- New `case_dap_gather_captured_zone` (same harness, no new fixtures).
- RED before the production change: `AssertionError {'ssget_x': 1, ... ssmemb: 4 ...}` — the GUI gather still performed a drawing-wide selection.
- GREEN after: PASS.
- Deterministic counters at gather level (selected SRC / all layers): `ssget_x` 1 -> 0, `ssmemb` 4 / 5 (only captured candidates). Forty off-zone source lines on a matching type/layer add zero host reads: every counter identical with and without them.
- Full real `cp-bo-run "DAP"` path with 30 off-zone TALUY sources: gather `ssget "X"` 1 -> 0, captured-candidate enumeration (`ssmemb`) 37 -> 7, bbox 7, off-zone reads `[]`. Other legitimate drawing-wide passes remain (`all X` 5 -> 4), so the whole command was not falsely required to be scan-free.
- Accepted-outcome equivalence, baseline vs patch: identical single `-BOUNDARY` request, seed `[15.0, -21.0, 0.0]`, source set `{daydap, lin, rin, rout, sdong, taluy}`, identical warning notes, `nmade 0` / `ndot 1` / `nmiss 1`, sources unchanged.
- Captured-order permutations (natural, reversed, rotated) produce the same request/seed/source set, the same warnings and the same final drawing; the gather returns records in captured order (reversed by the existing cons), never a handle sort. Exact-distance ties stay governed by the existing `case_dap_source_extent` record-order coverage.
- Preservation asserted in the same case: empty zone -> `(nil nil)` with zero selections and zero reads; non-GUI path still performs exactly one `ssget "X"` and returns the same record set; hidden/frozen, invisible, annotation, output-layer, cross-window and cross-space cases are unchanged.
- Full `check_kl_export.py`, `check_low_line.py`, `check_cpdg_boundary.py --layout-only` and `check_kl_export.py --gui-routing-only` PASS. Known pre-existing unrelated failures were not re-run or repaired.

## Boundaries and existing work

GSD debug initiated by orchestrator. Relevant current sources are modular under autolisp/. Read .claude/CLAUDE.md and docs/autolisp.md (relocated from root) before changes. Preserve one BOM/CRLF, actual mandatory Taluy/bottom fixed peer bounds, all geometry, exact station/radius/zone/source identity, native tokens, result validation and owned cleanup. Never suppress the real cp-dap-audit-points/path/valid/covers/accept helpers.

Previous quiet patch is in the working tree and currently STAGED alongside pre-existing documentation/state changes; this pass preserved both it and the index. No git add, commit, push, branch, reset, stash or unstaging. No AutoCAD/GUI/COM/MCP/DWG access, no host deployment, no package changes or external services. Native checks stay manual; do not fabricate approval or time measurements.

Previous task and current independent verification: full check_kl_export, check_low_line, layout-only and GUI routing PASS. Known existing failures: check_cpdg_boundary 'the run label must be a local'; check_h566_activex 'native entity reader remains'; check_h566_registration_perf aggregate oracle mismatch (now 1153 hosts / 47c29d1b426af7cec32606bb7f5fd3404203645638fe537d6aac41ef95ec1184). Do not repair unrelated tests/oracles or re-run the entire baseline unnecessarily.

## Native request (next, manual)

Deploy only `autolisp/functions/bocat-records.lsp` through the normal C:/h566 workflow (the loader loads modules; no other source module changed in this pass) and reload H566. Then run one H566 -> Bo lớp đắp on the same drawing and return:

1. The complete `[H566 time]` block from `bat-dau-doc-marker [GetXData]` through `DAP/tong`, unfiltered.
2. Every warning/refusal line, including the Taluy/Đáy đắp warning.
3. The measured seconds from the last click to command completion.
4. Whether the accepted outline and the source warning are still correct.

`DAP/tong` and `DAP/gom-net` give the direct before/after comparison; the previous values are 14.813 s and 14.172 s. No speedup claim until this log arrives.

## Speed confirmed by the user (scope-limited)

- The user explicitly confirmed the previous DAP profile is faster: **14.813 s -> 0.734 s** total.
- This confirms speed only; it does not establish geometry correctness, source closure, result acceptance, or broader native verification.
