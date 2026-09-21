---
schema_version: 1
open_count: 25
waived_count: 0
fixed_count: 1
total_count: 26
last_updated: 2026-09-21T03:29:37.844Z
---

# Broken Windows Ledger

> Cross-phase defect register. With `workflow.windows_enforce` enabled, `/gsd-ship` blocks while `open_count > 0`.
> Waive with `gsd-tools windows waive <id> "<reason>"` (reason required).
> Mark fixed with `gsd-tools windows fixed <id>`.

| id | phase | kind | file | line | description | status | reason | recorded_at | resolved_at |
|----|-------|------|------|------|-------------|--------|--------|-------------|-------------|
| 1 | 03 | lint-warning | tests/test_area.py | 4 | pre-existing ruff F401: unused 'import json' in test_area.py (predates 03-08; out of scope) | open |  | 2026-09-01T07:33:18.073Z |  |
| 2 | 08 | deviation | .planning/phases/08-carryover-gates-and-agy-tracer/evidence/UAT-01-outcome.md | 104 | D-16-UAT-D06-preview.md claimed by the AGY session was never persisted on disk; sign-off bound to in-session review + hash-bound approvals row; gaps named not fabricated (UAT-01-outcome 7.1) | open |  | 2026-09-09T10:09:10.184Z |  |
| 3 | 08 | deviation | .planning/phases/08-carryover-gates-and-agy-tracer/evidence/AGY-01-tracer-record.md | 119 | Session screenshots never saved to repo; evidence/screenshots/ empty — honest gap carried from 08-04 | open |  | 2026-09-09T10:09:10.545Z |  |
| 4 | 10 | skipped-test | tests/test_ocr_runtime.py | 181 | test_ocr_mapping_unrotated_rotation270 skips on this machine (no vie/eng tessdata); runs after the D-09 per-user install (10-04) | open |  | 2026-09-14T05:08:48.831Z |  |
| 5 | 11 | lint-warning | tests/test_kcs_mcp.py | 823 | pre-existing ruff E741 ambiguous variable name 'l' (predates 11-02; out of scope, left untouched) | open |  | 2026-09-16T11:45:49.341Z |  |
| 6 | 12 | deviation | src/kcs_core/culvert_reconcile.py |  | after_adjustment is BVTC-based (not takeoff-based as the plan text states); the 12-01 REC-02 acceptance body pins the BVTC reading — reconcile in /gsd-verify-work | open |  | 2026-09-17T10:38:43.251Z |  |
| 7 | 12 | deviation | src/kcs_core/culvert_reconcile.py |  | PURCHASE_DECISION_FIELDS had to land in culvert_reconcile.py during Task 1: the Phase 11 CUL-04 source guard forbids the purchase vocabulary inside takeoff.py, so the surveyed row shape is named beside its reader instead | open |  | 2026-09-17T10:51:21.527Z |  |
| 8 | 12 | deviation | src/kcs_core/ops.py |  | a second ReconcileError class (kcs_core.reconcile) shadowed the culvert one in ops.py imports, so culvert reconcile refusals (--reconcile-adjust and the new reference close) escaped as unhandled exceptions instead of envelopes; the earthwork handler is now qualified and the culvert one keeps the bare name (fixed in 12-04 Task 1, b43416c) | open |  | 2026-09-17T11:07:11.652Z |  |
| 9 | 12 | deviation | src/kcs_core/culvert_reconcile.py |  | verify_reference RETURNS a preparing report (status/rows/blockers) instead of raising on a not-yet-closed set, because the 12-01 REC-03 Wave-0 body asserts report['status'] == 'preparing'; only a CLOSED set that diverges raises. The op maps preparing to a paused envelope (exit 2). The plan interfaces text said a preparing set raises | open |  | 2026-09-17T11:07:14.565Z |  |
| 10 | 12 | deviation | src/kcs_core/culvert_output.py |  | build_quantity_workbook refuses a draft=True target whose name does not say DRAFT: the 12-01 test_doc04_quantity_workbook body requires OutputError for run/culvert/output/quantity.xlsx before it exists, and the plan's refusal list (existing path / xlsm / locked run) does not name this arm. It is the D-16 complement: a draft file may not carry an approved-looking name | open |  | 2026-09-17T11:23:42.634Z |  |
| 11 | 12 | deviation | src/kcs_core/ops.py |  | op_culvert_output_build treats a MISSING run/culvert/reconcile/purchase.json as a DRAFT blocker (named in data.blockers) instead of an error, because the green 12-01 test_doc07_official_gate builds a run with no purchase artefact and requires status paused + draft true. The plan's 'output-build requires purchase.json' still holds: the purchase workbook is written ONLY when that file exists | open |  | 2026-09-17T11:23:46.875Z |  |
| 12 | 12 | deviation | tests/test_culvert_output.py |  | the doc06 PDF+content-check contract lives in a NEW body (test_doc06_export_pdf_and_content_check) instead of being folded into the Wave-0 test_doc06_pdf_matches_workbook / test_doc06_source_unchanged, which keep their assertions byte-for-byte: those build a workbook directly, so there is no staged export.json for export_workbooks_pdf to read | open |  | 2026-09-17T11:23:47.199Z |  |
| 13 | 12 | deviation | src/kcs_core/culvert_output.py |  | columns are widened to what they hold (capped at 26) because Excel clips a long reference code against its non-empty neighbour at the default width, so the printed main row could not be traced back to the appendix on paper (D-11). Found while checking the exported PDF text | open |  | 2026-09-17T11:23:47.528Z |  |
| 14 | 12 | deviation | src/kcs_core/ops.py |  | the release op, its all-or-nothing promote and the audit_payload read-only split landed in the Task 1 commit rather than Task 2's: test_doc07_whole_set calls op_culvert_release(..., confirm=False), so Task 1's verify command cannot be green without them | open |  | 2026-09-17T11:43:59.964Z |  |
| 15 | 12 | deviation | tests/test_kcs_mcp.py |  | test_parity_culvert_reference's final assertion becomes the 12-06 contract: a closed reference set no longer leaves _culvert_blockers empty, so the body now asserts the step-2 refusal verbatim instead of equality with [] (12-04's assertion is superseded, not weakened - it still pins the culvert:reference content key and the absence of a release row) | open |  | 2026-09-17T11:44:03.131Z |  |
| 16 | 12 | deviation | src/kcs_core/culvert_output.py |  | official_blockers does NOT re-derive the mandatory-row and rule-token conditions from rows.json: a closed reference set can only exist once culvert_reconcile._reference_blockers accepted the whole mandatory scope, and a reference that is not closed is already refused by reference_blockers, so re-checking would duplicate step 1 in a second place that could disagree with it | open |  | 2026-09-17T11:44:03.474Z |  |
| 17 | 13 | deviation | tests/test_eval.py |  | Wave-0 scorer fixtures sharpened with _locked_score_run: extractor_original_only, one_to_one, manual_rate and thresholds had no persisted records to score (assertions unchanged) | open |  | 2026-09-19T16:54:12.890Z |  |
| 18 | 13 | deviation | src/kcs_core/eval.py |  | write_region_image (spec'd helper, tested) is not yet called by write_report: the report links the image each error row already recorded, and 13-07's real runs render clips with it | open |  | 2026-09-19T17:13:01.723Z |  |
| 19 | 13 | deviation | src/kcs_core/ops.py |  | op_eval_lock keeps the D-05 human_evidence audit key out of the envelope data: echoing it would make the CLI and MCP envelopes differ permanently on an identical lock decision (RUN-02). The block is recorded on run/eval/catalog.json and read back from there. | open |  | 2026-09-19T17:38:25.686Z |  |
| 20 | 13 | deviation | src/kcs_core/profile.py |  | profile.py and eval.py were not in the plan's files_modified: validate_human_evidence was extracted from official_provenance so the EVAL-01 catalogue lock reuses the ONE guard, and lock_catalog records the block on catalog.json as an audit key outside the hashed identity body. The guard is unchanged, not relaxed. | open |  | 2026-09-19T17:38:26.018Z |  |
| 21 | 13 | unmet-truth | .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md |  | 13-07 Task 2's acceptance criterion 'names a run id' is UNMET in substance: no AGY vector run could be driven, so no id exists. The literal wording is satisfied only by the Phase 08 tracer run the host-log extract came from, which the pack explicitly declines to present as vector coverage. A live AGY vector case is still required for AGY-02. | open |  | 2026-09-20T02:20:38.905Z |  |
| 22 | 13 | unrun-verify | .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md |  | 13-07 Task 1's acceptance criterion 'throwaway elicit action is one of accept, cancel, error' is UNMET: no host round-trip was observed, so the file records the token elicitation_not_observed and the 2026-09-09 probe cancel is quoted as history only. | open |  | 2026-09-20T02:20:39.246Z |  |
| 23 | 13 | deviation | src/kcs_core/eval.py |  | 13-07 real-store finding, deliberately UNFIXED pending D-15: extract_host_log returns envelope null on every row because the host payload re-encodes Arguments as a string between the call object and the reply, so objects[position+1] is the arguments, never the envelope. Fix candidate: scan forward for the next printable object carrying a status key. Until this is decided, no host log can feed a D-08 parity table. | open |  | 2026-09-20T02:20:39.608Z |  |
| 24 | 13 | deviation | .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md |  | 13-07 scan case is a named gap (no_independent_scan): D-01 answered none and no real clear scan exists on this machine. No raster twin or PNG render was substituted. ocr_status is ready (vie+eng, smoke ok), so the document is the missing input, not the engine. | open |  | 2026-09-20T02:20:39.965Z |  |
| 25 | 13 | deviation | src/kcs_core/eval.py |  | CR-03 closed: _parity_row refuses n_steps at most 0 | fixed |  | 2026-09-20T11:17:56.938Z | 2026-09-20T11:18:07.393Z |
| 26 | 13 | deviation | .planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md |  | 13-14: Task 3's blocking-human gate was not re-raised on the this_resume_d01 none branch; the plan's skipped-none / not_measured branch was executed instead (no gold fill existed to perform) | open |  | 2026-09-21T03:29:37.844Z |  |

````json
[
  {
    "id": 1,
    "kind": "lint-warning",
    "phase": "03",
    "file": "tests/test_area.py",
    "line": 4,
    "description": "pre-existing ruff F401: unused 'import json' in test_area.py (predates 03-08; out of scope)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-01T07:33:18.073Z",
    "resolved_at": null
  },
  {
    "id": 2,
    "kind": "deviation",
    "phase": "08",
    "file": ".planning/phases/08-carryover-gates-and-agy-tracer/evidence/UAT-01-outcome.md",
    "line": 104,
    "description": "D-16-UAT-D06-preview.md claimed by the AGY session was never persisted on disk; sign-off bound to in-session review + hash-bound approvals row; gaps named not fabricated (UAT-01-outcome 7.1)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-09T10:09:10.184Z",
    "resolved_at": null
  },
  {
    "id": 3,
    "kind": "deviation",
    "phase": "08",
    "file": ".planning/phases/08-carryover-gates-and-agy-tracer/evidence/AGY-01-tracer-record.md",
    "line": 119,
    "description": "Session screenshots never saved to repo; evidence/screenshots/ empty — honest gap carried from 08-04",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-09T10:09:10.545Z",
    "resolved_at": null
  },
  {
    "id": 4,
    "kind": "skipped-test",
    "phase": "10",
    "file": "tests/test_ocr_runtime.py",
    "line": 181,
    "description": "test_ocr_mapping_unrotated_rotation270 skips on this machine (no vie/eng tessdata); runs after the D-09 per-user install (10-04)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-14T05:08:48.831Z",
    "resolved_at": null
  },
  {
    "id": 5,
    "kind": "lint-warning",
    "phase": "11",
    "file": "tests/test_kcs_mcp.py",
    "line": 823,
    "description": "pre-existing ruff E741 ambiguous variable name 'l' (predates 11-02; out of scope, left untouched)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-16T11:45:49.341Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 6,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/culvert_reconcile.py",
    "line": null,
    "description": "after_adjustment is BVTC-based (not takeoff-based as the plan text states); the 12-01 REC-02 acceptance body pins the BVTC reading — reconcile in /gsd-verify-work",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T10:38:43.251Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 7,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/culvert_reconcile.py",
    "line": null,
    "description": "PURCHASE_DECISION_FIELDS had to land in culvert_reconcile.py during Task 1: the Phase 11 CUL-04 source guard forbids the purchase vocabulary inside takeoff.py, so the surveyed row shape is named beside its reader instead",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T10:51:21.527Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 8,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/ops.py",
    "line": null,
    "description": "a second ReconcileError class (kcs_core.reconcile) shadowed the culvert one in ops.py imports, so culvert reconcile refusals (--reconcile-adjust and the new reference close) escaped as unhandled exceptions instead of envelopes; the earthwork handler is now qualified and the culvert one keeps the bare name (fixed in 12-04 Task 1, b43416c)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:07:11.652Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 9,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/culvert_reconcile.py",
    "line": null,
    "description": "verify_reference RETURNS a preparing report (status/rows/blockers) instead of raising on a not-yet-closed set, because the 12-01 REC-03 Wave-0 body asserts report['status'] == 'preparing'; only a CLOSED set that diverges raises. The op maps preparing to a paused envelope (exit 2). The plan interfaces text said a preparing set raises",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:07:14.565Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 10,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/culvert_output.py",
    "line": null,
    "description": "build_quantity_workbook refuses a draft=True target whose name does not say DRAFT: the 12-01 test_doc04_quantity_workbook body requires OutputError for run/culvert/output/quantity.xlsx before it exists, and the plan's refusal list (existing path / xlsm / locked run) does not name this arm. It is the D-16 complement: a draft file may not carry an approved-looking name",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:23:42.634Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 11,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/ops.py",
    "line": null,
    "description": "op_culvert_output_build treats a MISSING run/culvert/reconcile/purchase.json as a DRAFT blocker (named in data.blockers) instead of an error, because the green 12-01 test_doc07_official_gate builds a run with no purchase artefact and requires status paused + draft true. The plan's 'output-build requires purchase.json' still holds: the purchase workbook is written ONLY when that file exists",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:23:46.875Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 12,
    "kind": "deviation",
    "phase": "12",
    "file": "tests/test_culvert_output.py",
    "line": null,
    "description": "the doc06 PDF+content-check contract lives in a NEW body (test_doc06_export_pdf_and_content_check) instead of being folded into the Wave-0 test_doc06_pdf_matches_workbook / test_doc06_source_unchanged, which keep their assertions byte-for-byte: those build a workbook directly, so there is no staged export.json for export_workbooks_pdf to read",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:23:47.199Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 13,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/culvert_output.py",
    "line": null,
    "description": "columns are widened to what they hold (capped at 26) because Excel clips a long reference code against its non-empty neighbour at the default width, so the printed main row could not be traced back to the appendix on paper (D-11). Found while checking the exported PDF text",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:23:47.528Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 14,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/ops.py",
    "line": null,
    "description": "the release op, its all-or-nothing promote and the audit_payload read-only split landed in the Task 1 commit rather than Task 2's: test_doc07_whole_set calls op_culvert_release(..., confirm=False), so Task 1's verify command cannot be green without them",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:43:59.964Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 15,
    "kind": "deviation",
    "phase": "12",
    "file": "tests/test_kcs_mcp.py",
    "line": null,
    "description": "test_parity_culvert_reference's final assertion becomes the 12-06 contract: a closed reference set no longer leaves _culvert_blockers empty, so the body now asserts the step-2 refusal verbatim instead of equality with [] (12-04's assertion is superseded, not weakened - it still pins the culvert:reference content key and the absence of a release row)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:44:03.131Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 16,
    "kind": "deviation",
    "phase": "12",
    "file": "src/kcs_core/culvert_output.py",
    "line": null,
    "description": "official_blockers does NOT re-derive the mandatory-row and rule-token conditions from rows.json: a closed reference set can only exist once culvert_reconcile._reference_blockers accepted the whole mandatory scope, and a reference that is not closed is already refused by reference_blockers, so re-checking would duplicate step 1 in a second place that could disagree with it",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-17T11:44:03.474Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 17,
    "kind": "deviation",
    "phase": "13",
    "file": "tests/test_eval.py",
    "line": null,
    "description": "Wave-0 scorer fixtures sharpened with _locked_score_run: extractor_original_only, one_to_one, manual_rate and thresholds had no persisted records to score (assertions unchanged)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-19T16:54:12.890Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 18,
    "kind": "deviation",
    "phase": "13",
    "file": "src/kcs_core/eval.py",
    "line": null,
    "description": "write_region_image (spec'd helper, tested) is not yet called by write_report: the report links the image each error row already recorded, and 13-07's real runs render clips with it",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-19T17:13:01.723Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 19,
    "kind": "deviation",
    "phase": "13",
    "file": "src/kcs_core/ops.py",
    "line": null,
    "description": "op_eval_lock keeps the D-05 human_evidence audit key out of the envelope data: echoing it would make the CLI and MCP envelopes differ permanently on an identical lock decision (RUN-02). The block is recorded on run/eval/catalog.json and read back from there.",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-19T17:38:25.686Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 20,
    "kind": "deviation",
    "phase": "13",
    "file": "src/kcs_core/profile.py",
    "line": null,
    "description": "profile.py and eval.py were not in the plan's files_modified: validate_human_evidence was extracted from official_provenance so the EVAL-01 catalogue lock reuses the ONE guard, and lock_catalog records the block on catalog.json as an audit key outside the hashed identity body. The guard is unchanged, not relaxed.",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-19T17:38:26.018Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 21,
    "kind": "unmet-truth",
    "phase": "13",
    "file": ".planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-vector.md",
    "line": null,
    "description": "13-07 Task 2's acceptance criterion 'names a run id' is UNMET in substance: no AGY vector run could be driven, so no id exists. The literal wording is satisfied only by the Phase 08 tracer run the host-log extract came from, which the pack explicitly declines to present as vector coverage. A live AGY vector case is still required for AGY-02.",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-20T02:20:38.905Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 22,
    "kind": "unrun-verify",
    "phase": "13",
    "file": ".planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-mcp-cache.md",
    "line": null,
    "description": "13-07 Task 1's acceptance criterion 'throwaway elicit action is one of accept, cancel, error' is UNMET: no host round-trip was observed, so the file records the token elicitation_not_observed and the 2026-09-09 probe cancel is quoted as history only.",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-20T02:20:39.246Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 23,
    "kind": "deviation",
    "phase": "13",
    "file": "src/kcs_core/eval.py",
    "line": null,
    "description": "13-07 real-store finding, deliberately UNFIXED pending D-15: extract_host_log returns envelope null on every row because the host payload re-encodes Arguments as a string between the call object and the reply, so objects[position+1] is the arguments, never the envelope. Fix candidate: scan forward for the next printable object carrying a status key. Until this is decided, no host log can feed a D-08 parity table.",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-20T02:20:39.608Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 24,
    "kind": "deviation",
    "phase": "13",
    "file": ".planning/phases/13-independent-acceptance-and-agy-e2e/evidence/AGY-scan.md",
    "line": null,
    "description": "13-07 scan case is a named gap (no_independent_scan): D-01 answered none and no real clear scan exists on this machine. No raster twin or PNG render was substituted. ocr_status is ready (vie+eng, smoke ok), so the document is the missing input, not the engine.",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-20T02:20:39.965Z",
    "resolved_at": null,
    "milestone": "v1.1"
  },
  {
    "id": 25,
    "kind": "deviation",
    "phase": "13",
    "file": "src/kcs_core/eval.py",
    "line": null,
    "description": "CR-03 closed: _parity_row refuses n_steps at most 0",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-09-20T11:17:56.938Z",
    "resolved_at": "2026-09-20T11:18:07.393Z",
    "milestone": "v1.1"
  },
  {
    "id": 26,
    "kind": "deviation",
    "phase": "13",
    "file": ".planning/phases/13-independent-acceptance-and-agy-e2e/evidence/EVAL-02-report.md",
    "line": null,
    "description": "13-14: Task 3's blocking-human gate was not re-raised on the this_resume_d01 none branch; the plan's skipped-none / not_measured branch was executed instead (no gold fill existed to perform)",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-21T03:29:37.844Z",
    "resolved_at": null,
    "milestone": "v1.1"
  }
]
````
