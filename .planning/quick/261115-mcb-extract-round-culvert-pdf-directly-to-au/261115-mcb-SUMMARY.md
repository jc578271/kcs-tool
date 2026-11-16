---
phase: quick-261115-mcb
plan: "01"
subsystem: pipe-pdf
status: complete
completed: 2026-11-15
tags: [python, pdf, ocr, openpyxl, workspace, draft]
actuals:
  tasks: 3
  commits: 0
plan_head_before: bf93d40d1c821a21551b2e062ff1aa4dc94adde5
plan_head_after: bf93d40d1c821a21551b2e062ff1aa4dc94adde5
requirements-completed: [QUICK-261115-mcb]
key-files:
  created:
    - src/kcs_core/pipe_pdf.py
    - tests/test_pipe_pdf.py
  modified:
    - docs/cong-tron.md
---

# Quick 261115-mcb — direct PDF-to-Excel extraction pilot

## Delivered scope

A local, runnable Python entry point now extracts culvert fields directly from explicitly selected PDF regions through the existing local OCR helper and publishes a NEW ordinary DRAFT XLSX plus raw evidence. It does not import the reference workbook or reuse its numeric values. The actual end-to-end pilot covers ONE culvert using selected pages 4–5 of the workspace PDF; it is not a full-document takeoff or a complete quantity calculation.

- `src/kcs_core/pipe_pdf.py`: `build_pdf_draft` and module `main`, required workspace/PDF/pages/layout/XLSX/evidence arguments, strict bounded layout validation, source/layout/model-data hashes, raw tokens, source/view bboxes and rotation transforms, normalized fields and explicit pending reasons.
- Uses unchanged shared workspace path policy, `ocrimg.ocr_region_words`, and existing literal-safe workbook writing/formatting. Original pages are never rotated/saved: upright normalization occurs only on an inserted in-memory page copy.
- Three sheets: `Chi_Tiet_Cong`, `Bang_Chung`, `Chua_Xac_Nhan`, all DRAFT. Populated detail cells link to evidence IDs; formula-like strings remain literal. `included` is empty, `approved_totals` null, `confirmed` false and engineering approval pending.
- Actual pilot reads station, diameter, explicit openings, culvert type and material. Wall/length/design segments/K1/K2 and quantities remain blank/pending. No new quantity engine, material profile default or approval API call was added.
- Existing out/scratch destinations are checked before OCR; outputs are create-new, exact-workspace-contained and cleaned up only if created by the failing invocation. Earlier drafts and inputs remain immutable.
- `docs/cong-tron.md` section 9 documents the repeatable isolated module command, layout contract, bounds, exit statuses and limitations with generic paths. CLI/MCP adapters were not changed by this task.

## Corrective acceptance

Main found and reproduced two plan-invariant defects after the first executor handoff, then returned narrowly scoped corrections to the same Haiku executor:

1. Bound schedule openings/diameter must not be admitted unless title and schedule stations corroborate. Missing/conflicting identity now keeps those fields pending while preserving candidates/evidence; independently readable title-only material/type remain proposals.
2. Schedule diameter candidates must be compared after explicit unit normalization. Conflicting effective m/mm values now remain pending; equivalent units reconcile, with raw values/units/operands retained.

Corresponding regressions were added and common test fixtures replaced with wholly synthetic stations, dimensions, page sizes/indexes and crops; actual job evidence remains under the selected workspace. Main replayed the saved actual OCR evidence through the final parser: valid pilot values were unchanged, so no further OCR run or artifact overwrite was needed.

## Actual outputs and repeatability

Effective workspace remains exactly `workspaces/4. tra_linh/cong_tron`.

- Delivered workbook: `out/cong_tron_pdf.draft-261115-mcb-v2.xlsx`.
- Raw extracted evidence/report: `scratch/quick-261115-mcb/pilot-run-v2/report.json`.
- Selected regions/configuration: `scratch/quick-261115-mcb/pilot-layout.json`; this contains coordinates/hash/configuration, not extracted answers.
- Initial independent acceptance and verifier: `scratch/quick-261115-mcb/pilot-independent-acceptance.json` and `verify_pilot.py`.
- Final main acceptance after corrections: `scratch/quick-261115-mcb/pilot-main-final-acceptance.json`.
- Planning navigation/layout/runtime evidence and page renders remain in `scratch/quick-261115-mcb/`.

Detailed job-specific values, source/model/output hashes, exact actual command and runtime evidence belong to those workspace-local records, not shared engineering defaults. The original pilot pair was preserved; v2 is the handoff artifact. Successful DRAFT publication returned exit 2 / `paused`; retrying its existing destinations returned exit 1 without changing inputs or either saved pair. Reference XLSX was not used for extraction. Main independently verified both source PDF and reference XLSX still match their original hashes.

Run from checkout root using the existing Windows `.venv`, Python `-I`, the trusted `src` bootstrap shown in guide section 9, and `--workspace`, `--pdf`, `--pages`, `--layout`, `--xlsx`, `--evidence`. New attempts require distinct output and evidence names. Installed PyMuPDF/Tesseract and existing local vie+eng assets were reused; no setup/download/config change occurred.

## Verified results

- Final executor focused suite: **66 passed, 1 deselected**.
- Main independently reran full offline suite after corrections: **662 passed, 9 deselected, 9 warnings in 39.95 seconds**.
- Warnings: two existing openpyxl unsupported-WMF/drop notices and seven existing ZipFile cleanup/unraisable-exception warnings in tabular tests. No failed tests; host-marked tests were deliberately excluded.
- Main Ruff check on `src/kcs_core/pipe_pdf.py` and `tests/test_pipe_pdf.py`: **passed**.
- Main `git diff --check`: **passed**; staging area remained empty.
- Main visually read the selected PDF renders and independently inspected the workbook/report: populated fields match, exactly one culvert is included as a DRAFT proposal, missing inputs stay blank, per-field evidence comments are present, no spreadsheet formulas or approved totals.
- Main direct parser checks: mismatched stations refused for bound fields; conflicting effective units refused; equivalent mm/m reconciled; saved actual OCR evidence produces the same normalized pilot values under final code.

The initial acceptance JSON retains the earlier 659-test run unchanged. The additional final-main acceptance JSON records the final 662-test rerun and current extractor hash. No evidence was overwritten to make historical records appear newer.

## Graph and workflow

Repository `kcs-tool`, existing checkout, branch `v1.4`, unchanged HEAD `bf93d40`. Planner Sonnet; executor Haiku; no worktrees/clones, stage/commit/push, installs, external uploads/services, model/runtime-group changes or CAD/Office/AGY startup.

Pre-edit shared OCR impact was HIGH, with `propose_fields_ocr`/`propose_grid_ocr` and upstream CLI/MCP culvert flows; shared OCR was deliberately reused unchanged. Guide file impact was LOW, importing README/GEMINI. New-file/parser impact returned UNKNOWN because symbols are unindexed, not because they are unused; literal references were checked before the additive implementation/corrections. No other existing shared function was changed by this quick task. STATE is outside the graph (UNKNOWN); direct references and the GSD schema-backed append are used for additive bookkeeping, not an all-clear safety claim.

No commit was authorized under the retained continuation boundary; workflow commit steps and commit-only graph detect-changes were skipped. No clean/exhaustive graph-change claim is made. A future authorized commit must first obtain complete nonpartial/nontruncated detect_changes. Previous task's dirty source/adapters/workspace changes and untracked modules/tests remain user-owned and unstaged.

Executor Markdown-summary output was unavailable; the orchestrator wrote this closure after independent checks and owns STATE bookkeeping. ROADMAP and milestone completion state remain unchanged.

## Remaining engineering gates

Confirm drawing version, selected geometry, units, scope and field association. Extract/confirm wall thickness, length, design segments and K1/K2 before quantity use; establish material/profile applicability separately. The current command requires a selected-region layout and supports a bounded pilot, not automatic discovery of every culvert. Expand the extractor only against independently verified samples. Automated checks establish extraction correctness for the selected fields, never engineering approval or official release.
