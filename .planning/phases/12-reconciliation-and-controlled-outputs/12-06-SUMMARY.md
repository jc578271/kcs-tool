---
phase: 12-reconciliation-and-controlled-outputs
plan: 06
subsystem: culvert-output
tags:
  - culvert
  - audit
  - approval
  - release
  - export-id
  - sha256
  - cli
  - mcp

requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "the staged four-file set and its export.json (12-05), culvert_reconcile._effective_tokens / rows.json row model (12-01/12-02)"
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "culvert:reference content key + closed reference set (12-04), _run_domain and the culvert-domain skip of the earthwork golden row (12-01)"
  - phase: 05-kcs-dossier-export
    provides: "dossier._write_json_atomic, the never-overwrite -2/-3 stem rule (promote_pair), pdfimg.require_run_artifact"

provides:
  - "culvert_output.promote_set: the whole D-14 set promoted into ONE accepted, never-overwritten location holding two xlsx, two pdf, audit.json and export.json"
  - "culvert_output.official_blockers / reference_blockers: every refusal named, one home shared by the release op and the audit"
  - "ops.op_culvert_output_release (alias op_culvert_release) + CLI --output-release + MCP culvert_output_release: one gate, no skip/force option on either driver"
  - "audit gate culvert_release keyed culvert:release:{export_id}, registered BEFORE the areas:confirm fall-through"
  - "quantities.culvert row traces and outputs.culvert_export (six files + live sha256) in the audit pack"

affects:
  - 13

actuals:
  tokens: 15186
  tasks: 3
  commits: 3

plan_head_before: 939cb33abe31d6db0da2a6e90d52042c603fd93b

tech-stack:
  added: []
  patterns:
    - "release is one decision over the bytes of a whole set: the token hashes {export_id, four sha256}, so a re-export of any member stale-dates it instead of licensing what it never saw"
    - "read-only seam for the builder: audit.audit_payload assembles the verdict without writing, so promotion can ask 'would this be accepted' without leaving an immutable audit.json behind"
    - "an accepted set is located by the release decision's own export id, never by newest-file mtime; a second promotion lands in -2 with the first set byte-identical"
    - "one home for a refusal: the op and the audit both call culvert_output.reference_blockers / official_blockers, so the two can never disagree about OFFICIAL"
    - "a read path joins its path directly when the guarded accessor would re-hash sources and write a lock into run.json"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_output.py
    - src/kcs_core/ops.py
    - src/kcs_core/audit.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_output.py
    - tests/test_audit.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "the Wave-0 acceptance bodies call the op by the name op_culvert_release; the plan names it op_culvert_output_release. Both spellings are kept as one implementation (an alias), because the bodies are the contract and must not be rewritten to fit a later name (DOC-07)"
  - "promote_set checks the audit verdict through audit.audit_payload rather than build_audit: writing run/audit.json first would leave an immutable accepted audit for a set that then failed to promote, and a second promotion would be refused by the immutability guard"
  - "an accepted export.json records the FIVE hashable members (four binaries + audit) and names itself under `manifest`: a manifest cannot hash itself, and outputs.culvert_export adds the sixth with a live sha256 so the audit still shows six real hashes"
  - "the release content key is computed from the staged bytes re-hashed now, not from the manifest: hashing the manifest alone would leave the decision 'current' after a staged member was rewritten on disk"
  - "_culvert_blockers delegates to culvert_output instead of restating the conditions, and a closed reference set alone no longer leaves it empty — a closed set is step 1 and licenses no file (D-15)"
  - "the audit builder stays read-only: it joins rows.json and the staging path directly because culvert_reconcile.rows_path and takeoff.rule_path both re-hash the recorded sources and would write a lock into run.json (D-01, D-03)"

metrics:
  duration: 21m
  completed: 2026-09-17
  tasks: 3
  files: 8

status: complete

requirements-completed:
  - DOC-07
  - AUD-03

coverage:
  - id: D1
    description: "Release is whole-set and all-or-nothing: the four staged files are re-hashed against what the export recorded, copied into ONE set directory, and the record beside them carries the sha256 of every member written; one failed member promotes nothing, and a second promotion of the same id lands in -2 with the first set byte-identical"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_promote_whole_set"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_promote_all_or_nothing"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_promote_by_export_id"
        status: pass
    human_judgment: false
  - id: D2
    description: "Two-step approval: a token_valid culvert_reference licenses nothing; the culvert_release decision hashes the ACTUAL staged file sha256s; rewriting a staged member stale-dates that decision in the ledger and refuses the next release"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_two_step"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_release_two_step_token"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_whole_set"
        status: pass
    human_judgment: false
  - id: D3
    description: "The refusals are named, never replaced by a zero or a default: unclosed or stale reference, missing/stale purchase rule table, missing purchase artefact, ONE pending purchase group, a DRAFT staged set, a member whose bytes moved, a failed content check, and a missing step-2 decision — each one keeps the envelope paused with no ledger row and nothing promoted"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_release_pending_purchase_group"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_official_gate"
        status: pass
    human_judgment: false
  - id: D4
    description: "No bypass: neither argparse nor the MCP tool list carries a skip/force/bypass option, a release without a named reviewer is an error that promotes nothing, and the gate lives only in the shared op"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_release_requires_reviewer"
        status: pass
      - kind: integration
        ref: "tests/test_culvert_output.py#test_doc07_no_bypass"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
    human_judgment: false
  - id: D5
    description: "A culvert-only run that released its whole set reaches kind accepted with domain culvert and an empty checkpoints list, WITHOUT demanding the K95/K98 both-fixture golden row; an earthwork run still demands it"
    requirement: AUD-03
    verification:
      - kind: unit
        ref: "tests/test_audit.py#test_aud03_culvert_accepted"
        status: pass
      - kind: unit
        ref: "tests/test_audit.py#test_aud03_culvert_domain_skips_golden"
        status: pass
      - kind: integration
        ref: "pytest tests/test_golden.py tests/test_golden_gate.py tests/test_audit.py tests/test_dossier.py"
        status: pass
    human_judgment: false
  - id: D6
    description: "Every culvert number is traceable: one quantities.culvert trace per reconcile row with component, locator, source sha256, formula, operands, conversion and rounding rule ids and the group decision id — each genuinely absent one named in `pending` rather than left as a hole"
    requirement: AUD-03
    verification:
      - kind: unit
        ref: "tests/test_audit.py#test_aud03_culvert_trace"
        status: pass
    human_judgment: false
  - id: D7
    description: "outputs.culvert_export names the released export id and the SIX accepted files with their live sha256, located by the decision's own export id"
    requirement: AUD-03
    verification:
      - kind: unit
        ref: "tests/test_audit.py#test_aud03_culvert_payload"
        status: pass
      - kind: integration
        ref: "git diff --stat -- tests/golden/ (empty)"
        status: pass
    human_judgment: false
  - id: D8
    description: "Is the paused envelope's reason list actually actionable to the engineer at the desk — does each refusal point at the artefact or option that resolves it, and does the six-file accepted set read as one version rather than six loose files"
    requirement: DOC-07
    verification: []
    human_judgment: true
    rationale: "The automated checks prove the reasons exist and that nothing is promoted while they stand. Whether a named blocker is enough for an engineer to act on without reading the source is a reading of the wording against the desk workflow, not a string comparison."
---

# Phase 12 Plan 06: Whole-Set Release and the Culvert Audit Pack Summary

Six artefacts — two workbooks, their two PDFs, the audit and the set manifest — are released as ONE version under one export id, or the run stays honestly DRAFT with named refusals; a culvert-only audit pack now traces its own numbers and no longer asks a K95/K98 fixture for a culvert's data.

## Performance

- **Duration:** 21m
- **Tasks:** 3/3
- **Commits:** 3 (`2873068`, `43e0ab6`, `f4ed3fd`)
- **Files modified:** 8
- **Suite:** 516 passed / 0 failed (was 505 passed / 2 failed — the two Wave-0 DOC-07 bodies are GREEN)

## What landed

### Task 1 — Whole-set promote by export id (`2873068`)

`culvert_output.promote_set(run_dir, export_id, reviewer, driver)` re-hashes the staged members before copying anything, requires `official_blockers` to be empty, requires a `culvert_release` decision over those exact hashes, then copies all four into a never-overwritten set directory and writes `audit.json` + `export.json` beside them. Any failure deletes what THIS call wrote. `accepted_sets` / `accepted_set` / `released_export_id` locate the set by id; `_unique_set_dir` extends the `dossier._unique_stem_paths` `-2`/`-3` rule from a pair to a whole set (dossier.py itself untouched).

`audit.build_audit` was split into a read-only `audit_payload` plus the writer, so promotion can obtain the accepted/draft verdict without leaving an immutable `run/audit.json` behind for a set that then fails.

### Task 2 — The gate, registered and wired (`43e0ab6`)

`audit._decision_key` now returns `culvert:release:{export_id}` for gate `culvert_release`, registered BEFORE the `areas:confirm` fall-through (Pitfall 6), and `_current_hashes` supplies the current hash by re-hashing the staged bytes. `_culvert_blockers` delegates to `culvert_output.reference_blockers` + `official_blockers` + the accepted-set existence check, so the pack and the release op cannot disagree about OFFICIAL.

CLI `--output-release` and MCP `culvert_output_release` both call `op_culvert_output_release`; neither driver exposes a skip/force option, and only the op writes the ledger row. `tests/test_kcs_mcp.py` `INTEGRATE_TOOLS` and `PROPOSAL_APPROVE_NAMES` list the new tool.

### Task 3 — The culvert audit pack (`f4ed3fd`)

`quantities.culvert` carries one trace per `rows.json` row: identity, locator, source sha256, formula, operands, rule refs, the conversion/rounding rule ids that ground it, the group decision id and the adjustment decision id — with each genuinely absent field named in `pending`. `outputs.culvert_export` names the released export id, the set directory and the six members with their live sha256.

## Deviations from Plan

### Task-boundary deviations

**1. [Rule 3 - Blocking] The release op and the audit split landed in the Task 1 commit**
- **Found during:** Task 1
- **Issue:** Task 1's `<verify>` is `test_doc07_whole_set`, whose Wave-0 body calls `op_culvert_release(..., confirm=False)`. That op does not exist without `src/kcs_core/ops.py`, and `promote_set` cannot obtain its verdict without the `audit_payload` split — so the plan's stated Task 1 file list (`culvert_output.py`, `test_culvert_output.py`) could not produce a green Task 1.
- **Fix:** `ops.py` and `audit.py` were committed with Task 1; Task 2 then carried the audit gate registration, the CLI/MCP wiring and their tests.
- **Files modified:** src/kcs_core/ops.py, src/kcs_core/audit.py
- **Commit:** 2873068 (ledger entry 14 in `.planning/WINDOWS.md`)

**2. [Rule 1 - Bug] A 12-04 assertion superseded by the 12-06 contract**
- **Found during:** Task 2 (`tests/test_kcs_mcp.py::test_parity_culvert_reference`)
- **Issue:** that body ended with `assert _culvert_blockers(run_dir) == []` for a run with a closed, current reference set. D-15 step 2 makes exactly that state a draft, so the assertion encoded the pre-12-06 contract.
- **Fix:** the body now asserts the step-2 refusal verbatim instead of equality with `[]`; it still pins the `culvert:reference` content key and the absence of a `culvert_release` row from the step-1 close. Nothing was weakened or deleted.
- **Files modified:** tests/test_kcs_mcp.py
- **Commit:** 43e0ab6 (ledger entry 15)

### Deliberate simplification

**3. `official_blockers` does not re-derive the mandatory-row conditions**
- A closed reference set can only exist once `culvert_reconcile._reference_blockers` accepted the WHOLE mandatory scope, and a reference that is not closed is already refused by `reference_blockers`. Re-deriving "every mandatory row has data / an effective decision" from `rows.json` in `official_blockers` would duplicate step 1 in a second place that could disagree with it, so the condition is enforced once, at close time, and re-verified by the shipped `culvert_reference_verify` step (REC-03).
- Ledger entry 16.

## Known Stubs

None. Every value written into the accepted set comes from a persisted artefact; nothing is hardcoded empty or placeholder text.

## Verification

- Task 1: `PYTHONUTF8=1 uv run python -m pytest tests/test_culvert_output.py::test_doc07_whole_set -q` → pass
- Task 2: `... test_doc07_official_gate test_doc07_two_step test_doc07_no_bypass tests/test_kcs_mcp.py::test_typed_tools_not_dispatcher -q` → 4 passed
- Task 3: `... tests/test_audit.py::test_aud03_culvert_accepted test_aud03_culvert_trace test_aud03_culvert_payload test_aud03_culvert_domain_skips_golden tests/test_culvert_output.py::test_doc07_official_gate -q` → 5 passed
- Wave merge: `PYTHONUTF8=1 uv run python -m pytest tests/test_golden.py tests/test_golden_gate.py tests/test_audit.py tests/test_dossier.py -q` → 78 passed
- Whole suite: `PYTHONUTF8=1 uv run python -m pytest -q` → **516 passed, 0 failed**
- `git diff --stat -- tests/golden/` → empty; no file under `templates/` was opened or written

## Self-Check: PASSED
