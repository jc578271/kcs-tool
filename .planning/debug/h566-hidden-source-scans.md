---
status: awaiting_human_verify
trigger: "rà soát lại xem có phân đoạn nào quét layer ẩn không, nếu có thì xóa đi"
created: 2026-10-22
updated: 2026-10-22
native_uat: pending
---

## Current Focus

hypothesis: Shared layer-list filtering and current source-entity admission now prevent hidden source geometry reads without filtering owned output or H566REG recovery metadata.
test: Offline implementation accepted: all three required checkers and diff --check PASS; original-defun counterfactuals fail as expected and fixed reapplication passes 3/3; manual real-defun mutants killed 3/3, with unavailable Stryker explicitly skipped.
expecting: Native UAT on a manually opened work copy confirms the same OFF/frozen/DXF60 source refusal and visible-source/registered-marker behavior; do not infer native verification from bounded tests.
next_action: Await manual native-workflow verification. Keep this session unarchived with native_uat pending; if a native failure is reported, resume from the recorded exact scan inventory without running hosts or committing automatically.
reasoning_checkpoint:
  hypothesis: Shared source collectors and remembered/direct calibration omit current layer/entity visibility checks, so native database selections and stale samples admit hidden source geometry outside GUI membership filtering.
  confirming_evidence:
    - Offline real bc-records on one OFF LINE returned that source and made one bbox call.
    - Real gui-src returned the OFF remembered guide and cpg-offset measured 0.0; broad bc-gather made a second hidden bbox call.
    - All three baseline checkers passed, showing their existing registration-specific hidden test does not cover sibling collectors/calibration.
  falsification_test: With only layer OFF/frozen or DXF60 changed, shared collectors must return no hidden records and perform zero hidden bbox/segment/curve reads; visible and visible-locked controls must still produce their original geometry/calibration.
  fix_rationale: Generalize the existing layer-list visibility helper and add one current entity predicate at source boundaries before enumeration/geometry. Anchor output-only entnext walks with bc-tail-first instead of ever falling back to the drawing start. Keep gui-zone-has metadata membership and explicit H566REG XDATA decoding unchanged.
  blind_spots: No native AutoCAD or viewport-freeze UAT is available/authorized. Only native layer DXF70 freeze, DXF62 off color and DXF60 entity visibility can be exercised offline; native crossing/COM behavior remains UAT pending.
  candidate_causes:
    - code: Collectors and live sample readers assume ssget X / remembered ENAME imply visible source.
    - config: Native layer color below zero or freeze bit set; locked bit is separate and must not become a read veto.
    - data: DXF60=1 hides an individual entity on an otherwise visible layer.
  and_gate: Yes; missing source-boundary checks combine with OFF/frozen layer state or DXF60 invisibility. Both the layer-list and individual/stale-entity admission paths need enforcement; no timing/environment defect required.
bug_class: bohrbug
recall: MemPalace tools and knowledge-base.md are absent; no prior-resolution candidate. GitNexus tools are unavailable, so trace callers directly with source search.
strategy: Deterministic bounded-host reproduction and working backwards from geometry calls. SBFL skipped because the bounded Lisp host has no per-test coverage; git bisect skipped because this is a newly changed visibility policy in a dirty tree.

## Symptoms

expected: The user will turn source layers on; no fallback search or geometry processing of hidden source layers is wanted.
actual: The last change only guaranteed visible TK registration and removed the GUI hidden-guide recovery. User now requests a complete pass for remaining hidden-layer scans and removal of those code paths.
errors: No error message reported.
timeline: New policy explicitly supersedes earlier hidden-source support requirements for source geometry discovery.
reproduction: Synthetic off/frozen source geometry, both GUI and standalone collectors/calibration, with visible controls and already registered markers.

## Boundaries

- The request is to remove hidden-source scanning code, never delete drawing entities or saved registration metadata.
- No AutoCAD/DWG/GUI/COM/MCP host operation, no external AI CLI, no peer host requests, no staging/commit/push/reset.
- Preserve all existing dirty files. Protected src/kcs_cli/main.py SHA256: ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689.
- Keep marker TEXT/tiny endpoint dots on H566_lytrinh and GUIDE on H566_<original source layer>. Original-layer XDATA, V2 compatibility, exact calibration, upper-endpoint circles and axis X remain intact.
- Retain minimal H566REG metadata/ownership reads necessary to recover or replace registered marker pairs. Such metadata inspection is not hidden-source geometry discovery. Do not turn saved numbers or pairs into unvalidated geometry.
- Filter off/frozen source layers before database enumeration where possible, and before any detailed geometry reads otherwise. Keep locked-but-visible input layers readable unless an existing command separately requires editability. Do not alter layer states.
- Reuse shared visibility logic rather than scattering new workarounds; preserve performance caches and cleanup on error/Esc. Native LSP/DCL keep one UTF-8 BOM and CRLF. Localize new loop variables for native AutoLISP dynamic scope.
- Run check_kl_export.py, check_cpdg_boundary.py, check_low_line.py and git diff --check; add tests showing hidden geometry is not read, not just dropped after reading.

## Evidence

- timestamp: 2026-10-22
  checked: Session/bootstrap and dirty-tree baseline.
  found: Existing GSD session resumed with 0 evidence and 0 eliminated entries. No project skills or configured agent skills. Protected CLI SHA256 matches ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689. Seven tracked files were already dirty before this investigator; no host/peer tools used.
  implication: Limit this turn to source/checker fixes and existing debug/STATE tracking; preserve all unrelated changes.

- timestamp: 2026-10-22
  checked: Every ssget X and entnext occurrence plus callers of bc-records, bc-gather, kg-text-x, cpg-offset, cpg-tk-offset, gui-src and cp-st-ev.
  found: bc-records/bc-gather only apply gui-zone-has, which is unconditional outside GUI. kg-text-xs and cp-st-ev do not prefilter source layers. gui-src returns any remembered ENAME without current visibility validation; cpg-dong-x/cpg-offset then read it. cpg-off fallback enumerates unfiltered text/guide layers. Standalone DANHCAP/GIUAK98 and cpg-export have separate X scans. cp-reg-marks is explicit H566REG metadata and must not receive a global visibility gate. bc-hit-lays/bc-loop-box have nil-anchor entnext fallbacks that can walk sources instead of only new output.
  implication: Leading code hypothesis is incomplete visibility enforcement at shared source boundaries; test hidden standalone collectors and remembered calibration separately. Data/config alternatives are layer color/flag combinations and DXF60 invisibility, not locked-layer editability.

- timestamp: 2026-10-22
  checked: Baseline KL, CPDG boundary and low-line checkers; minimal real-defun reproduction with OFF LINE and visible station text.
  found: All three checkers PASS. bc-records([HIDDEN]) returned the OFF source with ssget_x=1 and bbox=1. gui-src returned its remembered ENAME, cpg-offset returned 0.0, and bc-gather(box,nil) also returned the hidden source (total bbox=2). No AutoCAD/drawing access occurred.
  implication: Confirmed deterministic root cause at shared source admission, not a native-host-only failure. New tests must assert zero hidden geometry calls and prefiltered database selections, not merely empty final results.

- timestamp: 2026-10-22
  checked: New case_source_visibility before/after shared source-boundary patch, plus complete existing checker suites.
  found: RED reproduced OFF standalone bc-records with one hidden bbox call. GREEN now covers OFF/frozen/DXF60 against visible and visible-locked controls in GUI and standalone for bc-records, broad bc-gather, kg-text-xs, gui-src, cpg-offset and cpg-off. All original KL behaviors still pass after updating only the superseded hidden-source CPDG expectation. The pre-existing off-station/per-section read limits remain, with the newly required visibility-only entget admission reads counted separately and bounded linearly. Boundary and low-line suites pass.
  implication: Shared admission prevents hidden geometry work without deleting visible geometry behavior, changing quantities or weakening marker pairing/source-immutability assertions. Still extend tests across remaining audited paths before acceptance.

- timestamp: 2026-10-22
  checked: Final exact offline command chain after the expanded zero-read matrix and last source edits.
  found: uv run --no-sync python -X utf8 scripts/check_kl_export.py PASS; uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py PASS; uv run --no-sync python -X utf8 scripts/check_low_line.py PASS; git diff --check PASS. The KL suite includes visible-locked controls, mixed OFF/frozen/DXF60 sources, stale/direct samples, resolver evidence, blank hidden KL columns, owned-marker recovery/Draw with hidden or deleted sources, axis/upper-endpoint behavior and linear read bounds.
  implication: Required offline regressions and held-out neighbors pass; native AutoCAD UAT remains pending and has not been substituted with synthetic results.

- timestamp: 2026-10-22
  checked: Investigator-only production delta against scratch/h566-visibility-baseline.bin, original-defun counterfactuals and real-defun admission mutants.
  found: The displayed baseline-to-current diff changes only source admission, exact source-layer filters, visible-only diagnostics and live output-tail anchoring; no quantity formula, pairing/ownership decoder, output geometry implementation or protected CLI hunk was replaced. The exact case_source_visibility test rejects original bc-records (OFF source returned with one bbox call), original gui-src and original cpg-dong-x individually. Manual in-memory mutants bypassing DXF60, treating LOCKED bit 4 as hidden, and omitting layer prefiltering are all killed (3/3). Restoring fixed definitions passes the same regression 3/3. No on-disk revert, stash, reset or source-layer change was performed.
  implication: Revert-and-reconfirm passes without disturbing unrelated dirty edits. The specified zero-read oracle distinguishes early filtering, entity invisibility and retained visible-locked behavior rather than only final results. Stryker itself is not configured for AutoLISP; manual mutation checks are supplemental and must be labelled as such.

- timestamp: 2026-10-22
  checked: Complete executable scan inventory in D:/cty566/kcs-tool/autolisp/hoang_566.lsp and the direct/remembered readers reached from those scans.
  found: Exactly 10 executable ssget X sites and 9 executable entnext sites. The audit classification below distinguishes source geometry from owned output and explicit marker provenance; comments mentioning scans are not executable sites.
  source_discovery_a:
    - c:DANHCAP (ssget X line 1488): picked layer list is filtered before either standalone X or crossing selection; gui-zone-has AND current entity admission precede source segments/bbox. Existing editability restrictions are retained.
    - bc-gather (X 2409) and bc-records (X 2443): exact escaped visible layer lists precede selection, no X when the list becomes empty, and current DXF60/layer admission precedes bbox. bc-gather's documented nil request means all visible layers via the T sentinel; bc-records nil remains empty.
    - kg-text-xs (X 2998): current layer visibility precedes X/crossing, the layer name is escaped, and source admission precedes kg-text-x. No hidden text alignment is measured.
    - c:GIUAK98 (X 3689): early guide-layer visibility refusal precedes selection; candidates are admitted before tb-segs. Station calibration is separately guarded. GUI batch obstacle boxes are collected once only from admitted source entities, without per-station rechecking of the cache.
    - cp-st-ev (Text TK X 6511, station X 6530): both layer lists are filtered before X; membership plus entity visibility precede alignment/bbox. cp-st-dongs and cp-reg-dongs filter their station layer lists and keep one command-scoped evidence cache.
    - cpg-export (station X 8312, REGION X 8446): text and REGION lists are filtered before X; entity guards precede text/outline geometry and diagnostic counts. KL outlines use bc-records; requested KL columns stay present with hidden-source cells blank.
    - Direct and remembered sources at gui-src/gui-picked, cp-gui-lay-of/cpg-pick, kg-text-x, gui-dong-dx/gui-tk-dx, cpg-dong-x, cpg-offset/cpg-tk-offset, cpg-off, cp-reg-one, cp-role-items, cp-k98-ok, kb-src-segs and cp-curve-segs are gated before source geometry. Both calibration entities must pass before either geometry reader is called; no hidden-TK recovery exists.
    - bc-hit-lays crossing candidates only contribute layer metadata after current source visibility admission. cp-reg-one direct GUI/standalone obstacle sources are admitted before bbox; explicitly owned TAG measurements remain a separate output path.
    - CPDG's bc-gather-fed inrecs/old-out is an input geometry snapshot and follows visible source, captured-zone and station-circle admission. cp-out-recs/cp-out-here remain unchanged; no extra hidden-layer recovery scan or whole-drawing fallback was introduced.
  owned_output_b:
    - bc-tail-first (entnext 2323,2325), bc-count (2336), bc-hit-lays new-output walk (2365), bc-loop-box (2483), bc-retag (2500), and cp-bo-try retag walk (5857) are retained. All start from a live pre-command tail; bc-hit-lays/bc-loop-box no longer turn a nil/deleted anchor into a full-drawing read.
    - kg-limit-copy, new boundary boxes/retagging and explicitly owned TAG boxes remain readable as output. Low-level bc-ent-box, tb-segs, kg-segs and vertex utilities are not globally filtered, since they also serve owned output.
    - tb-heavyverts (entnext 227,236) is a parent-POLYLINE vertex/SEQEND chain, not database discovery. It remains unchanged; source callers have admission before reaching it, while owned-output callers retain their parent-bound traversal.
  registration_metadata_c:
    - cp-reg-marks (X 3095) is intentionally retained without source visibility filtering and requests explicit H566REG XDATA via entget. cp-reg-app-of, cp-reg-owned/cp-reg-owned-of, cp-reg-marks-set and cp-reg-recs keep V2 schema, role/layer checks, pair identity and endpoint/axis provenance.
    - cp-reg-one ownership checks and c:H566DONGTK continue to use persisted metadata. Re-registration, replacement/cleanup and Draw from hidden/deleted sources are still covered by the passing unchanged ownership assertions. Source-layer color lookup for an output layer is metadata, not a source geometry recovery.
  implication: Every X/entnext site has an explicit source/output/metadata classification; visibility does not become an ownership filter or a global low-level geometry veto.

- timestamp: 2026-10-22
  checked: Final safety constraints, native text encoding and planning tracking.
  found: Protected D:/cty566/kcs-tool/src/kcs_cli/main.py SHA256 remains ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689. Production LSP and DCL each contain exactly one UTF-8 BOM and CRLF only. No Stryker configuration is present. Exactly one five-column uncommitted row was appended to the existing STATE Quick Tasks Completed table. The original seven dirty tracked paths remain; CLI/DCL/sentinel and unrelated parent changes were not edited by this investigator. No AutoCAD, DWG, GUI, COM, host MCP, external agent or git write operation was used.
  implication: Offline implementation and required checks are complete without disturbing the host or unrelated edits. Keep native_uat pending and await manual verification rather than resolving/archiving or committing.

## Eliminated

- hypothesis: Strict captured GUI membership alone is sufficient for all source paths.
  evidence: Standalone gui-zone-has returns true; both shared collectors and direct/remembered calibration reproduced hidden geometry reads without any GUI capture.
  timestamp: 2026-10-22

## Resolution

root_cause:
  - code: Shared source discovery and remembered/direct calibration lacked current visibility admission before geometry; gui-zone-has only restricts GUI membership and is intentionally not a global entity visibility filter.
  - config/data trigger: OFF (negative layer DXF62), frozen (layer DXF70 bit 1), or entity DXF60=1 combined with those unguarded reads. LOCKED bit 4 alone is not hidden.
fix: Reuse cp-st-visible-lays for all source layer lists, with T for visible-layer-table collection and nil remaining empty; share cp-lay-visible-p and cp-source-visible-p before source geometry. Guard stale samples/direct calibration and output-only walk anchors. Retain explicit H566REG XDATA/owned-output traversal rather than globally filtering geometry primitives.
oracle_type: specified
verification:
  target_test:
    result: pass
    test: D:/cty566/kcs-tool/scripts/check_kl_export.py:case_source_visibility
    oracle: Specified zero hidden-source bbox/segment/curve calls, prefiltered OFF/frozen selections, retained visible and visible-locked geometry/calibration, exact visible KL row with blank hidden-source columns.
    stability: Expanded regression PASS after fix and again 3/3 after in-memory counterfactual/mutation checks.
  mutation_check:
    result: skipped
    reason_if_skipped: No Stryker configuration/toolchain for this AutoLISP bounded evaluator; no dependencies were installed.
    supplemental_manual_real_defun_mutants:
      result: pass
      mutant_killed: 3/3
      cases: DXF60 admission bypass; lock mask changed from 1 to 5; layer preselection filtering bypass.
  no_op_deletion:
    result: pass
    deletion_justified_by_rca: true
    evidence: Compared current production with the exact saved pre-investigator dirty baseline. Only hidden-source admission/recovery is refused by explicit policy; visible geometry, quantity formulas, native output implementations and H566REG ownership/recovery remain exercised. The only changed old behavior assertion expected hidden-source CPDG recovery and is superseded by the user's policy, not weakened to hide a regression.
  adjacent_tests:
    result: pass
    suites_run:
      - uv run --no-sync python -X utf8 scripts/check_kl_export.py
      - uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
      - uv run --no-sync python -X utf8 scripts/check_low_line.py
    includes: Exact quantities/rounding, source immutability, calibration, pair ownership/replacement, Draw from hidden/deleted sources, axis X, upper-endpoint centers, nil/dead tails, caches, bulk registration and linear read bounds.
  revert_and_reconfirm:
    result: pass
    method: Substituted exact original bc-records, gui-src and cpg-dong-x defuns individually in the same regression loader in memory only. The dirty working tree and baseline bytes were never reverted or stashed.
    bug_returned_on_revert: true
    fixed_on_reapply: true
    evidence: All three original-defun variants fail the exact regression; original bc-records returns an OFF guide with one bbox call. Fixed definitions then PASS 3/3.
  safety:
    result: pass
    diff_check: git diff --check PASS after final STATE row; no staging or git write operations.
    encoding: LSP and DCL each have one UTF-8 BOM and CRLF only.
    protected_cli_sha256: ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689
    host_operations: none
  guardrail_verdict: accepted
  acceptance_scope: Offline bounded-host implementation only; native AutoCAD selection/viewport/BOUNDARY/UNDO behavior and real workflow verification remain pending. No end-to-end native fix claim.
files_changed:
  - D:/cty566/kcs-tool/autolisp/hoang_566.lsp
  - D:/cty566/kcs-tool/scripts/check_kl_export.py
  - D:/cty566/kcs-tool/scripts/check_cpdg_boundary.py
  - D:/cty566/kcs-tool/.planning/debug/h566-hidden-source-scans.md
  - D:/cty566/kcs-tool/.planning/STATE.md
