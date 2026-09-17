---
phase: 12-reconciliation-and-controlled-outputs
plan: 05
subsystem: culvert-output
tags:
  - decimal
  - culvert
  - openpyxl
  - excel-com
  - pdf
  - draft
  - export-id
  - cli
  - mcp

requires:
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "rows.json row model (REC-01/D-02), the 12-01 build_quantity_workbook + export staging by export id, the culvert:reference audit key"
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "culvert_reconcile.compute_purchase / purchase_path: the sole purchase artefact this plan COPIES (12-03)"
  - phase: 12-reconciliation-and-controlled-outputs
    provides: "_culvert_blockers, so the DRAFT/OFFICIAL condition the build reads is the audit's own (12-04)"
  - phase: 05-kcs-dossier-export
    provides: "office.export_pdf (SaveAs FileFormat 57), dossier._write_json_atomic, pdfimg.require_run_artifact"

provides:
  - "build_quantity_workbook full sheet set: Tổng hợp (scope + per-material totals), Đối chiếu, Chi tiết, Phụ lục, Chưa giải — A3 landscape, repeating title rows, in-workbook DRAFT markers"
  - "build_purchase_workbook: Vật tư, Phụ lục, Chưa giải copied from reconcile/purchase.json — never recomputed, missing artefact refused by name"
  - "run/culvert/output/staging/<export_id>/export.json recording export id, draft flag and the sha256 of all four staged files"
  - "export_workbooks_pdf + content_check: PDF through office.export_pdf only, read back with pymupdf against the workbook"
  - "op_culvert_output_export plus CLI --output-export/--export-id and MCP culvert_output_export — no promotion, no approvals row, no skip flag"

affects:
  - 12-06
  - 13

actuals:
  tokens: 13174
  tasks: 3
  commits: 3

plan_head_before: 4cc5237b941620aa9a35fab9937193a464d26e9d

tech-stack:
  added: []
  patterns:
    - "a workbook is a projection of a persisted artefact: the writer recomputes nothing, so the book and the JSON can never disagree"
    - "DRAFT is written four ways (oddHeader, banner row inside print_title_rows, the Chưa giải sheet, đề xuất vs đã duyệt labels) and the FILE NAME may not claim the approved artefact either"
    - "one export id, one export.json: the staged set is selected by the id and its per-file sha256, never by newest-file mtime"
    - "the PDF is checked against the workbook it came from — marker, unresolved list and an identity token — so a silent host drop is an error, not a pass"
    - "a column is widened to what it holds (capped) so a printed reference code survives to paper instead of being clipped by Excel"

key-files:
  created: []
  modified:
    - src/kcs_core/culvert_output.py
    - src/kcs_core/ops.py
    - src/kcs_cli/main.py
    - src/kcs_mcp/server.py
    - tests/test_culvert_output.py
    - tests/test_kcs_mcp.py

key-decisions:
  - "the purchase book COPIES purchase.json and refuses a run that has none, by name: recomputing in the writer would create a second numeric path, and defaulting the table would put an unfounded order quantity on paper (D-05, D-07, D-09)"
  - "a missing purchase.json keeps the whole export DRAFT and is named in data.blockers rather than raising: the 12-01 output gate already treats an incomplete run as paused, and the plan's 'output-build requires purchase.json' still holds because the purchase xlsx is written only when the artefact exists"
  - "a DRAFT build may not write to a name that does not say DRAFT — the complement of D-16's 'not filename-only': the marker is in the book AND the name may not claim to be the approved artefact"
  - "columns are widened to their content (capped at 26) because Excel clips a long code against its non-empty neighbour: without it the printed main row carried 'rc-C30-bod' and could not be traced back to the appendix on paper (D-11)"
  - "the appendix is one line per SIDE, not per row: BVTC carries the bound cell, page, region and source sha, bóc tách carries the formula, the operand scope and the rule vocabulary, so the audit JSON is never the only explanation"
  - "content_check folds accents before comparing (RESEARCH A2): the host may ASCII-fold a Vietnamese header, and a tolerance is never assumed — both forms are compared"

metrics:
  duration: 11m
  completed: 2026-09-17
  tasks: 3
  files: 6

status: complete

requirements-completed:
  - DOC-04
  - DOC-06
  - DOC-07

coverage:
  - id: D1
    description: "The quantity workbook is the D-10/D-11 set — Tổng hợp, Đối chiếu, Chi tiết, Phụ lục, Chưa giải — with A3 landscape, fitToWidth 1/fitToHeight 0, repeating title rows, BVTC/bóc tách/điều chỉnh/chênh lệch on one row, and the appendix carrying formula, operands, unit, rules and file/page/region/cell"
    requirement: DOC-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc04_quantity_workbook"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_draft_markers"
        status: pass
    human_judgment: false
  - id: D2
    description: "Đối chiếu keeps every row, blocked ones included, and Tổng hợp labels an incomplete total and points at Chưa giải instead of publishing a number that looks like the whole culvert"
    requirement: DOC-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc04_quantity_workbook"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_draft_markers"
        status: pass
    human_judgment: false
  - id: D3
    description: "The purchase/order book is a second xlsx under ONE export id, copied from reconcile/purchase.json and never recomputed; a missing artefact is refused by name, a pending row keeps a null quantity, and no sheet of either book puts an order count in a BVTC/bóc tách column"
    requirement: DOC-04
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc04_purchase_workbook"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc05_purchase_pending_missing_field"
        status: pass
    human_judgment: false
  - id: D4
    description: "Both workbooks export to PDF through office.export_pdf (SaveAs FileFormat 57) and each PDF is read back with pymupdf against the workbook it came from: DRAFT marker, Chưa giải list and at least one identity/material token reach the paper"
    requirement: DOC-06
    verification:
      - kind: integration
        ref: "tests/test_culvert_output.py#test_doc06_export_pdf_and_content_check"
        status: pass
      - kind: integration
        ref: "tests/test_culvert_output.py#test_doc06_pdf_matches_workbook"
        status: pass
      - kind: integration
        ref: "tests/test_culvert_output.py#test_host_probe_oddheader_a3_print_area"
        status: pass
    human_judgment: false
  - id: D5
    description: "No .xlsm is saved, no template is opened, the exporter is never pointed at a non-.xlsx, and every recorded source is byte-identical after a full build-and-export round"
    requirement: DOC-06
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc06_no_xlsm_save"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc06_source_unchanged"
        status: pass
      - kind: integration
        ref: "tests/test_culvert_output.py#test_doc06_export_pdf_and_content_check"
        status: pass
    human_judgment: false
  - id: D6
    description: "DRAFT lives in the document — per-sheet oddHeader, a banner row inside print_title_rows, the Chưa giải sheet and đề xuất/đã duyệt labels — and the build reports paused; neither driver offers a skip/force/bypass argument, and the export promotes nothing"
    requirement: DOC-07
    verification:
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_draft_markers"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc07_official_gate"
        status: pass
      - kind: unit
        ref: "tests/test_culvert_output.py#test_doc06_output_export_flags"
        status: pass
      - kind: integration
        ref: "tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher"
        status: pass
      - kind: integration
        ref: "tests/test_culvert_output.py#test_doc07_no_bypass"
        status: pass
    human_judgment: false
  - id: D7
    description: "Is a DRAFT pair of workbooks+PDFs actually usable as a handover preview: readable on A3 paper, traceable row by row without the audit JSON, and unmistakably not the approved set"
    requirement: DOC-07
    verification: []
    human_judgment: true
    rationale: "D-16 is a judgment about what a preview MEANS to the engineer receiving it. Whether the printed page can be checked by eye (column widths, page breaks, whether the DRAFT banner reads as a warning rather than decoration) is a reading of the paper, not a string comparison — the automated check only proves the marker and a token reached the PDF."
---

# Phase 12 Plan 05: Two DRAFT Workbooks and Their PDFs Summary

Both handover books landed under one export id — the quantity/reconciliation set and the purchase/order book — each exported to PDF through Excel COM and read back against the workbook it came from, with DRAFT carried in the document rather than the filename.

## Performance

- **Duration:** 11 min (base `4cc5237` 18:12 → `97828ff` 18:23, +07:00)
- **Tasks:** 3/3
- **Commits:** 3 (measured `git rev-list --count 4cc5237..HEAD`)
- **Files:** 6 changed, 1032 insertions, 54 deletions

## Task Commits

| # | Task | Commit | Files |
| - | ---- | ------ | ----- |
| 1 | Full quantity workbook sheets and layout | `07c6a3e` | src/kcs_core/culvert_output.py |
| 2 | Purchase workbook + one export id | `c59b348` | src/kcs_core/ops.py, tests/test_culvert_output.py |
| 3 | PDF export, content check, CLI/MCP | `97828ff` | src/kcs_core/culvert_output.py, src/kcs_core/ops.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_culvert_output.py, tests/test_kcs_mcp.py |

## What Landed

**The quantity book is the D-10/D-11 set, not just a table.** `Tổng hợp` leads with
each material bucket's scope (the sorted union of the row and member scope ids), its row
count, its unresolved count and its total — and an incomplete total is `None` with
`còn dòng chưa giải` and a pointer at `Chưa giải`, never a number that reads like the whole
culvert. `Đối chiếu` keeps every row including blocked ones, with BVTC, bóc tách,
chênh lệch, điều chỉnh and sau điều chỉnh on ONE row and the đề xuất/đã duyệt labels telling
the sides apart. `Chi tiết` adds the component detail behind a D-02 group — one line per
member with its own scope id, formula, native quantity and rollup state, so a part is listed
and never added twice — and one line per line row otherwise. `Phụ lục` is the appendix D-11
asks for: one line per SIDE per row, the BVTC side carrying its evidence id, sheet, page,
region, cell and source sha256, the bóc tách side carrying its formula, operand scope and
rule vocabulary.

**Two refusals run before any writer.** `_refuse_target` resolves the target under the run
directory (`pdfimg.require_run_artifact`), refuses a `.xlsm` suffix, refuses an existing
path, and refuses a DRAFT build whose name does not say DRAFT. `_locked` refuses a
source-locked run. `build_purchase_workbook` adds a fourth: a missing
`run/culvert/reconcile/purchase.json` is an `OutputError` naming that artefact — there is no
default table and `compute_purchase` is never called from a writer.

**The purchase book is a copy, and it looks like one.** `Vật tư` carries the rule id,
material, spec, unit, the ONE approved basis, the source value, the loss allowance, the
gross, the commercial stock and its unit, the rounding mode and step, the purchase quantity,
the arithmetic residue and the contributing reconcile row ids; `Phụ lục` spells the chain out
in one cell per row; `Chưa giải` lists every pending row. No sheet of it labels a column
`BVTC` or `bóc tách`, and no sheet of the quantity book carries an order count — asserted,
not just intended (`test_doc04_purchase_workbook`).

**One export id describes four files.** `op_culvert_output_build` (extended, not replaced)
writes both xlsx under `staging/<export_id>/` and records the set in that directory's
`export.json` as `{export_id, draft, files:[{name, kind, sha256}]}`. A missing purchase
artefact keeps the whole set DRAFT and appears in `data.blockers`. `export_workbooks_pdf`
reads the manifest, converts every staged workbook through `office.export_pdf` —
`print_sheets` is the workbook's own visible sheet order — refuses a pdf that already
exists, refuses a staged name that is not `.xlsx`, and extends the manifest with the PDF
hashes rather than dropping what the build recorded.

**The paper is checked, not assumed.** `content_check` reads the workbook
(oddHeader → draft, `Chưa giải` sheet → unresolved rows, identifier-shaped cells → tokens),
reads the PDF with pymupdf, and requires the DRAFT marker, the Chưa giải marker and at least
one identity/material token, comparing accents as written and ASCII-folded (RESEARCH A2).
Any miss raises `OutputError` with every reason: a host that silently drops the header or
the banner is an error, never a pass. A real CLI run on a synthetic run produced
`export.json`, `quantity-DRAFT.xlsx/.pdf`, `purchase-DRAFT.xlsx/.pdf` and exit 0.

**Columns are widened so the paper is checkable.** At openpyxl's default width Excel clips a
30-character reference code against its non-empty neighbour; the exported PDF literally read
`rc-C30-bod` and `c30-body-g`. `_fit_columns` sizes each column to its longest cell (+2,
capped at 26) so the full `rc-C30-body-aaaa1111`, the locator `KL!D4 / c30-body-g1` and the
accented headers all survive to A3 paper.

## Acceptance

| Check | Result |
| ----- | ------ |
| `test_doc04_quantity_workbook` | **pass** |
| `test_doc04_purchase_workbook` (new) | pass |
| `test_doc05_purchase_pending_missing_field` | pass |
| `test_doc05_purchase_rule_gate` | pass |
| `test_doc06_pdf_matches_workbook` | pass (not skipped) |
| `test_doc06_no_xlsm_save` | pass |
| `test_doc06_source_unchanged` | pass |
| `test_doc06_export_pdf_and_content_check` (new) | pass |
| `test_doc06_output_export_flags` (new) | pass |
| `test_doc07_draft_markers` / `test_doc07_official_gate` / `test_doc07_no_bypass` | pass |
| `test_host_probe_oddheader_a3_print_area` | pass |
| `test_kcs_mcp.py::test_typed_tools_not_dispatcher` | pass |
| CLI `--output-export --export-id` on a synthetic run | exit 0, four files + export.json |
| CLI `--output-export` without `--export-id` | exit 1, names the selector |
| `git diff --stat -- tests/golden/` | empty (0 lines) |
| `git status --short templates/` | empty — no source touched |
| Full suite | **505 passed, 2 failed** |

The two remaining failures are exactly the bodies owned by 12-06, untouched:
`test_doc07_whole_set` and `test_doc07_two_step` (both `ImportError: op_culvert_release`).
The plan-05 body `test_doc04_quantity_workbook` is GREEN, and the suite went from
501 passed / 3 failed to 505 passed / 2 failed.

## Coverage

| Deliverable | Verified by | Judgment |
| ----------- | ----------- | -------- |
| the quantity book is the D-10/D-11 sheet set with A3 layout and appendix | `tests/test_culvert_output.py#test_doc04_quantity_workbook` | automated |
| blocked rows are kept and an incomplete total is labelled | `tests/test_culvert_output.py#test_doc04_quantity_workbook`, `#test_doc07_draft_markers` | automated |
| the purchase book is a copy under the same export id, never recomputed | `tests/test_culvert_output.py#test_doc04_purchase_workbook` | automated |
| DRAFT reaches the PDF, with the unresolved list and an identity token | `tests/test_culvert_output.py#test_doc06_export_pdf_and_content_check` | automated |
| no xlsm save, no template opened, sources unchanged | `tests/test_culvert_output.py#test_doc06_no_xlsm_save`, `#test_doc06_source_unchanged` | automated |
| both drivers reach one op; no skip flag; the export promotes nothing | `tests/test_kcs_mcp.py#test_typed_tools_not_dispatcher`, `tests/test_culvert_output.py#test_doc06_output_export_flags` | automated |
| whether the printed preview is genuinely checkable and unmistakably not approved | — | human (D-16 judgment) |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Correctness] The printed row could not be traced back to the appendix**

- **Found during:** Task 3, reading the exported PDF text of the first working export
- **Issue:** with no column widths set, Excel clips a text cell against its non-empty
  neighbour, so the A3 page carried `rc-C30-bod` and `c30-body-g` instead of the full codes.
  D-11 asks for a main row whose reference code and short source can be checked ON PAPER
  and for an appendix that makes the audit JSON non-essential; a clipped code satisfies
  neither — and `test_doc06_pdf_matches_workbook`'s old short-token assertion had hidden it.
- **Fix:** `_fit_columns` sizes each column to its longest cell (+2, capped at 26) after the
  rows are appended, so codes, locators and accented headers survive to the PDF while the
  sheet still fits one A3 page width (D-12's "never shrink the type").
- **Files modified:** src/kcs_core/culvert_output.py
- **Verification:** the exported `quantity-DRAFT.pdf` text now carries
  `rc-C30-body-aaaa1111`, `rc-C30-headwall-bbbb2222` and `KL!D4 / c30-body-g1` verbatim;
  `test_doc06_export_pdf_and_content_check` pins an identity token in the PDF text.
- **Committed in:** `97828ff` (Task 3)

### Plan-compliance notes (no commit boundary of their own)

1. **`build_quantity_workbook` refuses a DRAFT target whose name does not say DRAFT.** The
   plan lists three refusals (existing path, `.xlsm`, locked run), but the 12-01 Wave-0 body
   `test_doc04_quantity_workbook` asserts that
   `build_quantity_workbook(run_dir, run/culvert/output/quantity.xlsx, draft=True)` raises
   **before that file exists** (line 213), and the body was never edited. The rule is the
   complement of D-16 ("không chỉ thêm chữ DRAFT vào tên file"): the marker is in the
   workbook AND the file may not claim to be the approved artefact. Every other call site
   (`draft=False` with `quantity.xlsx`, or the DRAFT-named default) is unaffected. Logged to
   `.planning/WINDOWS.md`.
2. **A missing `purchase.json` is a DRAFT blocker, not an error.** The plan says
   "output-build requires purchase.json" and the acceptance repeats it. Implemented as:
   the purchase xlsx is written ONLY when the artefact exists, its absence is named in
   `data.blockers`, and the whole set stays DRAFT. Raising instead would turn the green
   12-01 body `test_doc07_official_gate` (which builds a run with no purchase artefact and
   asserts `paused` + `draft: True`) red, and a partial set that says so is the D-14
   contract. The refusal itself is pinned by `build_purchase_workbook` raising `OutputError`
   by name. Logged to `.planning/WINDOWS.md`.
3. **The doc06 PDF contract lives in a NEW body.** `test_doc06_export_pdf_and_content_check`
   exercises the full driver (`op_culvert_output_build` → `op_culvert_output_export` →
   `content_check`), because the Wave-0 `test_doc06_pdf_matches_workbook` and
   `test_doc06_source_unchanged` build a workbook directly with no staged `export.json` for
   `export_workbooks_pdf` to read. Both Wave-0 bodies keep their assertions byte-for-byte and
   stay green (not skipped); the new body also carries the export-round source-sha arm the
   12-05 behaviour text assigned to `test_doc06_source_unchanged`, which is a non-Excel body
   and must stay runnable without a host. Logged to `.planning/WINDOWS.md`.
4. **`--export-id` is a `p_culvert` value option, not a `culvert_action` flag.** The culvert
   subparser's action flags are a `required=True` mutually-exclusive group; the first draft
   put `--export-id` inside it and argparse rejected `--output-export --export-id <id>`
   outright. Caught by running the CLI end to end, not by a test — the flag now sits with the
   other value options and `test_doc06_output_export_flags` checks both names are present.
5. **Export order inside `data.checks` is the manifest's name-sorted order** (purchase before
   quantity), so callers must match on `kind`, not on position. The manifest is written with
   a sorted `files` list so its sha256 record is stable across runs.

## Issues Encountered

None beyond deviation 1 and the plan-compliance notes. Tasks 1 and 2 were green on the first
run after the code landed; Task 3 needed two iterations, both of which were test-expectation
errors of mine (a set-vs-list comparison, and `unresolved` detection reading only the first
column of `Chưa giải` — a purchase pending row's first cell is a NULL rule id).

## Known Stubs

None. Every key either writer emits is read back within this plan or by the next one:
`export.json`'s `files[].sha256` is re-verified by `test_doc06_export_pdf_and_content_check`
and is the record 12-06's `official_blockers` re-hashes; `content_check` returns
`draft`/`unresolved`/`tokens`/`chars`, all of which the export envelope carries; the appendix
and `Chi tiết` sheets read only keys the row model writes. No placeholder value, empty array
or unwired data source was introduced, so nothing beyond the four entries above went to
`.planning/WINDOWS.md`.

## Threat Flags

None beyond the plan's `<threat_model>`. T-12-01 holds: `_refuse_target` + `_locked` run
before any writer, `test_doc06_no_xlsm_save` proves both the builder and the exporter refuse a
non-`.xlsx`, and `test_doc06_source_unchanged` sha256s every recorded source.
T-12-06 holds: every path goes through `pdfimg.require_run_artifact`, the export id is
validated as a plain staging-set name (no separators, no `..`), and the set is selected by
the recorded id and hashes — never by mtime. T-12-04 holds: `op_culvert_output_export`
writes no approvals row, promotes no file and is reachable from both drivers with no
skip/force/bypass argument (`test_doc06_output_export_flags`, `test_doc07_no_bypass`).
T-12-SC: no new pip package.

## Decisions Made

- The purchase book copies `purchase.json` and refuses a run that has none, by name — a
  writer that recomputes would be a second numeric path, and a default table would put an
  unfounded order quantity on paper (D-05, D-07, D-09).
- A missing purchase artefact keeps the whole export DRAFT and is named rather than raising,
  so the set says what it is missing instead of disappearing (D-14).
- DRAFT is written four ways and the filename may not contradict it: the marker is in the
  book, and a draft file may not carry the approved artefact's name (D-16).
- The appendix is one line per SIDE, so a printed number keeps both its formula/operand
  chain and its locator trail without the audit JSON (D-11).
- Columns are sized to their content so the printed page is checkable — a clipped reference
  code is a paper defect, not a cosmetic one (D-11, D-12).
- The PDF check compares accents as written and ASCII-folded, because the host decides which
  form the page carries (RESEARCH A2).

## Next Phase Readiness

- 12-06 has exactly what its interfaces block names: `staging/<export_id>/export.json` with
  the export id, the draft flag and the sha256 of all four staged files
  (`quantity-DRAFT.xlsx`, `quantity-DRAFT.pdf`, `purchase-DRAFT.xlsx`, `purchase-DRAFT.pdf`
  for a DRAFT set). Its `official_blockers` re-hashes those files; `content_check` is already
  the recorded-check it can re-run.
- `export_workbooks_pdf` refuses a pre-existing pdf, so 12-06's re-export must use a fresh
  export id (which `_new_export_id` mints) — the release token then hashes the new set.
- The two RED bodies 12-06 owns (`test_doc07_whole_set`, `test_doc07_two_step`) are the only
  failures left in the suite (505 passed / 2 failed).
- No blockers.

## Self-Check

Files exist:

- [x] `src/kcs_core/culvert_output.py` (modified: `_fold`, `_rect_text`, `_rule_text`, `_fit_columns`, `_fill_tong_hop` scope column, `_fill_chi_tiet`, `_fill_phu_luc`, `_export_id_text`, `staging_dir`, `record_export`, `_refuse_target`, `_locked`, `build_quantity_workbook`, `purchase_path`, `build_purchase_workbook`, `visible_sheets`, `export_workbooks_pdf`, `_pdf_text`, `_in_text`, `_is_token`, `content_check`)
- [x] `src/kcs_core/ops.py` (modified: `op_culvert_output_build` over both workbooks + `record_export`, new `op_culvert_output_export`)
- [x] `src/kcs_cli/main.py` (modified: `--output-export`, `--export-id`, routing, import)
- [x] `src/kcs_mcp/server.py` (modified: `culvert_output_export` before `host_probe`)
- [x] `tests/test_culvert_output.py` (modified: `_write_purchase` helper, `test_doc04_purchase_workbook`, `test_doc06_export_pdf_and_content_check`, `test_doc06_output_export_flags`, the exporter arm of `test_doc06_no_xlsm_save`)
- [x] `tests/test_kcs_mcp.py` (modified: `INTEGRATE_TOOLS` + `culvert_output_export`)

Commits exist: `07c6a3e`, `c59b348`, `97828ff` — all three present on `docs/phase-07-context`.

## Self-Check: PASSED
