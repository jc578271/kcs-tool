---
phase: quick-261115-gik
plan: "01"
type: execute
wave: 1
depends_on: []
autonomous: true
requirements: [QUICK-261115-gik]
files_modified:
  - src/kcs_core/workspace.py
  - tests/test_workspaces.py
  - src/kcs_core/pipe_ordering.py
  - src/kcs_core/ops.py
  - tests/test_pipe_ordering.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
  - docs/cong-tron.md
estimate:
  tokens: 36000
  raw_tokens: 36000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - Explicitly selected nested workspaces remain the exact input/output/run boundary in core, CLI and MCP; parent, sibling and legacy fallback is forbidden.
    - The reference XLSX and PDF remain byte-for-byte unchanged; every imported value and PDF locator is unapproved reference evidence, not independent PDF extraction.
    - A reusable shared operation produces a new reference-shaped DRAFT XLSX with 25 detail columns, dynamic route summaries, explanations, provenance and row/step reconciliation.
    - Decimal calculations follow the explicitly selected conditional profile, preserve independent design counts and manual foundation overrides, and use Excel-compatible stepwise rounding.
    - Unconfirmed/error rows never enter approved totals; unsupported gasket quantities and bitumen/support-volume conversions remain pending/excluded rather than zero.
    - CLI and MCP invoke the same core operation, with no dependency changes, OCR, Office/CAD calls, invented approvals or official release path.
  artifacts:
    - path: src/kcs_core/workspace.py
      provides: Exact explicit nested workspace selection and correct nested run ownership without weakening containment
    - path: src/kcs_core/pipe_ordering.py
      provides: Reference import, proposed Decimal calculation, reconciliation and guarded DRAFT export
      exports: [build_ordering_draft]
    - path: src/kcs_core/ops.py
      provides: One five-key operation envelope for both adapters
      exports: [op_pipe_ordering]
    - path: src/kcs_cli/main.py
      provides: pipe --order-from-reference entry point
    - path: src/kcs_mcp/server.py
      provides: pipe_ordering public tool
    - path: tests/test_pipe_ordering.py
      provides: Synthetic import/calculation/export, security and CLI/MCP parity checks
    - path: tests/test_workspaces.py
      provides: Nested workspace lifecycle and containment regressions
    - path: docs/cong-tron.md
      provides: Reusable reference-import command and limitations, without job-specific examples
  key_links:
    - from: src/kcs_cli/main.py
      to: src/kcs_core/ops.py
      via: _cmd_pipe calls op_pipe_ordering with the explicit selected workspace
    - from: src/kcs_mcp/server.py
      to: src/kcs_core/ops.py
      via: pipe_ordering serializes the same op_pipe_ordering envelope
    - from: src/kcs_core/ops.py
      to: src/kcs_core/workspace.py
      via: resolve_workspace, workspace_input and workspace_target preserve the entire selection
    - from: src/kcs_core/ops.py
      to: src/kcs_core/pipe_ordering.py
      via: op_pipe_ordering delegates to build_ordering_draft after path validation
    - from: src/kcs_core/pipe_ordering.py
      to: src/kcs_core/golden.py
      via: GoldenProfile.round_report supplies the existing two-decimal ROUND_HALF_UP operation at each profile-defined rounding step
    - from: src/kcs_core/pipe_ordering.py
      to: src/kcs_core/pipe_scan.py
      via: Reuse PIPE_PI for the proposed bitumen surface calculation; do not invoke scan/catalog/volume workflows
---

<objective>
Implement the user's choice “Dùng dữ liệu mẫu trước”: import reference XLSX rows and source assertions, calculate/reconcile proposed round-culvert ordering quantities, and generate a NEW DRAFT workbook through reusable core code plus thin CLI/MCP adapters.

This is NOT extraction of dimensions from the scan-only PDF. The PDF supplies identity/hash and page-count metadata only. No OCR, page rendering, geometry inference or engineering approval is authorized.

Output: eight narrowly scoped source/test/doc changes and, during functional acceptance, a new workbook under the exact selected workspace's out/ directory. QUICK-261115-gik is this quick task's local requirement identifier, not a fabricated milestone requirement. There is no assigned ROADMAP phase or phase_req_ids.
</objective>

<execution_context>
Continue the already-open GSD quick workflow in this checkout. Execute tasks 1 → 2 → 3 sequentially, without delegation or worktrees. Respect the requested Haiku executor; do not change model/configuration settings. No staging, commits, pushes, installs, runtime-group changes, host configuration changes, cloud uploads, CAD/Office/AGY/Gemini calls or review subagents. Preserve unrelated working-tree changes and the GSD sentinel. Do not alter ROADMAP, STATE, CLAUDE instructions or the locked CONTEXT.

Discovery is Level 0: existing argparse/FastMCP, operation envelope, workspace guards, Decimal, PyMuPDF metadata and installed openpyxl patterns suffice. No external API/database integration or new package is involved. No research/checker/review workflow is requested. Estimate calibration returned factor=1, sample_count=0, confidence=low.
</execution_context>

<required_reading>
- D:/projects/kcs-tool/.planning/quick/261115-gik-reusable-round-culvert-ordering-takeoff-/261115-gik-CONTEXT.md
- D:/projects/kcs-tool/workspaces/4. tra_linh/cong_tron/scratch/quick-261115-gik/reference-inspection.md
- D:/projects/kcs-tool/docs/cong-tron.md
- D:/projects/kcs-tool/CLAUDE.md
- D:/projects/kcs-tool/.claude/CLAUDE.md
- D:/projects/kcs-tool/.claude/skills/gitnexus-impact-analysis/SKILL.md
</required_reading>

<context>
Use focused source ranges, not whole-file dumps of ops.py or server.py:
- src/kcs_core/workspace.py: shared selection, containment and run ownership.
- src/kcs_core/ops.py: envelope/_error_envelope at lines 110–149 and op_pipe_catalog at lines 3099–3116.
- src/kcs_cli/main.py: render_envelope at lines 155–181; _cmd_pipe at 524–550; pipe parser at 1390–1425; main at 1588–1613.
- src/kcs_mcp/server.py: pipe tools at lines 1291–1326; existing @mcp.tool / _dumps convention.
- src/kcs_core/culvert.py: cell_record at lines 1884–1955; reuse this per-cell evidence helper, not the run-writing read_xlsx_evidence workflow.
- src/kcs_core/golden.py: GoldenProfile.round_report at lines 13–24.
- src/kcs_core/pipe_scan.py: PIPE_PI at line 21; leave its scan/catalog and confirmed-volume behavior unchanged.
- src/kcs_core/run.py: sha256_file at lines 39–44.
- tests/test_workspaces.py: selection/lifecycle/link guards at lines 11–255.
- tests/test_kcs_mcp.py: in-process memory-session pattern at lines 2622–2690; tests/conftest.py already supplies asyncio.

Repository/index binding: kcs-tool, this existing checkout, HEAD bf93d40d1c821a21551b2e062ff1aa4dc94adde5. CLI graph is current; cached MCP index/FTS is not reliable. Use node .gitnexus/run.cjs with --repo . from the checkout root. Index flow enumeration was truncated during analysis; do not claim exhaustive flow coverage.

WARNING: _workspace_candidate has CRITICAL upstream impact: direct callers resolve_workspace, resolve_run, workspace_for_run; 99 impacted symbols and 30 affected processes spanning start, CLI/MCP, culvert approvals, PDF and dossier operations. _run_owner is also CRITICAL: resolve_run/workspace_for_run, 92 symbols and 29 processes. Keep changes centralized in workspace.py, and warn/report this impact before editing. build_parser is LOW with main as caller. _cmd_pipe is UNKNOWN in the graph; literal references confirm build_parser registers it through set_defaults(func=_cmd_pipe), then main dispatches args.func(args). UNKNOWN is not an all-clear.

Before editing any existing function, run its own CLI upstream impact, inspect direct callers/processes and report HIGH/CRITICAL. For UNKNOWN, confirm literal references, including pytest discovery for test functions. Do not modify existing envelope, rounding or evidence helpers. No commit is authorized. A final detect-changes --scope all is informative; partial/truncated/UNKNOWN output must be reported, not represented as a clean graph check.
</context>

<decisions>
The locked CONTEXT has unnumbered decisions. These local labels provide traceability without changing that file or inventing additional consent:
- D-01: Reusable src code; reference-XLSX-first import, not independent PDF extraction/OCR.
- D-02: Exact explicit nested workspace; no parent/sibling fallback.
- D-03: Immutable PDF/reference/template; new output under the selection, never overwrite.
- D-04: Job-specific evidence/discrepancies belong under the selection's scratch/quick-261115-gik/.
- D-05: Values, source claims and overrides remain proposals; no auto-confirmation, invented reviewer or official release.
- D-06: Decimal, Excel-compatible stepwise rounding, separate design/procurement/material/valuation and explicitly applicable profiles.
- D-07: Expose conflicting headers/caches/notes/duplicate sheets and unsupported gasket/conversion assumptions.
- D-08: Requested execution models, existing checkout, sequential writes, no git/dependency/host/cloud changes.
</decisions>

<dependency_graph>
| Task | Needs | Creates / newly usable capability | Checkpoint |
|---|---|---|---|
| 1 tracer | Existing start/check CLI and MCP paths, workspace helpers | Explicit nested selection works through both adapters to immutable source registration and nested run artifacts | No |
| 2 expansion | Exact selection/run policy from task 1 | A caller can produce and reconcile a reference-based DRAFT through one shared core operation | No |
| 3 expansion | Task 2's op_pipe_ordering contract | Engineers can use that operation from CLI/MCP and obtain the local functional-acceptance draft | No |

One execution wave, tasks sequential because task 3 extends task 2's test file. The tracer exercises both public adapters → shared operation/workspace/run core → source hashes and actual filesystem artifacts before expanding that same proven path into workbook ordering. Do not introduce a separate adapter-side path or quantity engine.
</dependency_graph>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: End-to-end explicit nested workspace through CLI and MCP</name>
  <reversibility rating="costly">Workspace ownership is shared by existing approval and output flows; preserve the interface and change only explicit descendant selection and its run-owner calculation.</reversibility>
  <files>src/kcs_core/workspace.py, tests/test_workspaces.py</files>
  <behavior>
    - New test_explicit_nested_workspace_lifecycle_cli_mcp starts/checks synthetic sources from an explicitly selected workspaces/A/domain/subdomain via CLI and an in-process MCP session; all runs and hashes belong to that exact directory, cwd is unchanged, and neither parent nor sibling receives artifacts.
    - Relative and absolute explicit nested selections round-trip identically through resolve_workspace, resolve_run and workspace_for_run; a parent-selected or sibling-selected run is rejected as belonging to a different workspace.
    - New test_explicit_nested_workspace_guards rejects workspaces itself, the entire _legacy subtree, development roots, escaping paths and an intermediate/final link or junction. Existing run-artifact escape protections still pass.
    - Existing implicit cwd inference remains unchanged; only replace the old assertion that explicitly selecting an existing nested directory must fail.
  </behavior>
  <action>
    Per D-02, D-03 and D-08, start with the failing nested CLI/MCP lifecycle test, not a helper-only test. Run impact for _workspace_candidate, _run_owner and any existing test function being edited; inspect their callers and issue the CRITICAL warning above.

    In _workspace_candidate accept an existing explicit descendant of workspaces/&lt;job&gt;/ without collapsing it to the first job component. Keep the top-level _legacy exclusion and rejection of repository/development roots. Check every path component from workspaces through the selected leaf with the existing _reparse helper, and retain resolved containment. Do not change workspace_input's established external-source behavior globally.

    In _run_owner recognize workspaces/&lt;job&gt;/&lt;optional-domain-components&gt;/runs/&lt;run-id&gt; by its immediate runs parent; the owner is the complete directory before that parent, not a fixed-depth ancestor. Preserve the external-workspace behavior, require the immediate run shape inside the repository, and let the existing resolve_run/workspace_for_run checks enforce workspace equality, manifests and run-tree containment. Do not change implicit cwd inference or duplicate resolution in adapters. Update only the contradictory explicit-nested assertion in the old containment test; retain every other safety assertion.
  </action>
  <verify>
    <automated>.venv/Scripts/python.exe -I -X utf8 -m pytest -q tests/test_workspaces.py -k "workspace_selection_and_containment or workspace_lifecycle_cli_mcp or explicit_nested or workspace_linked_run_is_rejected or run_artifact_link_escape_is_rejected or explicit_run_symlink_escape_is_rejected"</automated>
  </verify>
  <done>Both public adapters can register/check one synthetic source end-to-end under the exact nested selection, including correct later run ownership. No parent/sibling writes or weakened legacy/link guards. The pre-change five existing selected regressions passed in 3.30 seconds; new nested tests first fail, then pass.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Import, calculate, reconcile and export one shared reference-based DRAFT</name>
  <files>src/kcs_core/pipe_ordering.py, src/kcs_core/ops.py, tests/test_pipe_ordering.py</files>
  <behavior>
    - Synthetic workbooks use the reference's 25-column schema, arbitrary row counts, routes and station labels. Adding a row changes the detail/title/route summaries dynamically; the same station on different routes remains distinct. No real job documents or reference quantities enter fixtures.
    - Missing values remain missing, supplied zero counts remain zero, invalid/non-finite/fractional counts are rejected, and design H/K/L counts are never inferred from length or each other. Ambiguous duplicate station+route scope is reported rather than silently deduplicated.
    - Safe literal arithmetic such as =13.25+12.75 and =17*2 produces exact Decimal proposals even without an Excel cache. Unsupported expressions, external references, calls, division by zero and excessive expressions stay pending with a locator; cached values never masquerade as recalculation.
    - Explicit profile selection covers L below/at/above 50, K2 at 7/8/19/20, first-match branch precedence, two-opening rates/head lumps counted once, bitumen count once, and half-away-from-zero rounding. Manual numeric Q overrides survive with their original basis and a separate profile-comparison delta.
    - Unselected profiles do not silently apply material/procurement rates. Imported rows never become confirmed, included official rows remain empty, and approved totals remain null. Invalid input rows are also excluded from preview aggregation; unsupported gasket/conversion fields remain null with reasons.
    - Output is a new ordinary XLSX, never an input/template save. Source hashes are unchanged; existing output, output=source, outside/parent/sibling targets and linked escape paths fail without modifying inputs. Imported formula-looking text is stored as literal text, not active spreadsheet formulas.
  </behavior>
  <action>
    Per D-01 through D-07, add tests first and keep the entire domain implementation in the new small pipe_ordering module. Add build_ordering_draft(reference, source, xlsx, *, profile=None) for validated paths and op_pipe_ordering(reference, source, xlsx, root=None, profile=None) in ops.py. The operation requires a non-empty explicit root; reuse resolve_workspace, workspace_input and workspace_target. For THIS operation also pass both resolved input paths through workspace_target: absolute input acceptance in workspace_input is not authorization to read a parent/sibling source. Reject XLSM, unsupported extensions, missing files and unknown profile IDs before writing. Reuse envelope/_error_envelope conventions and return only the existing five keys.

    Import: dual-open the reference with openpyxl read_only=True, data_only=False/True and keep_links=False; close both handles and never save either. Reuse culvert.cell_record for raw/formula/cache/operand/locator evidence; add missing/approval metadata without mistaking its raw text representation for a usable numeric value. Read Chi_Tiet_Cong A:Y, with the reference header at row 5 and data after it; discover the end from actual populated rows and total labels, not a title or fixed end-row. Retain invalid populated rows in the audit. Identity is source hash + sheet + source row, not station alone. Required proposed inputs are station, recognized route, positive integral openings, positive D/t/L, and independently supplied nonnegative integral H/K/L. Normalize Vietnamese route spelling/case/spacing only to the three known route groups; unknown routes remain pending, not the main-route fallback.

    Source assertions: find source-map sheets by the Nguon_Boc_Tach_ prefix rather than a row-count suffix. Its header is row 4: A STT, B station, C route, D aperture/openings, E length, F claimed Acrobat pages, G drawing title, H claimed dimension excerpt, I claimed structural-detail basis. Join only unambiguous reference row identifiers plus station/route; preserve unmatched/ambiguous claims as issues. Retain F:I and technical/explanation/notes cells with workbook locators. Hash both files using sha256_file; read only PDF page_count with PyMuPDF and close it. Store the PDF hash with every page assertion, label page numbering as a 1-based imported claim, and flag out-of-range/ambiguous claims without treating any as verified extraction. Do not call pipe scan/catalog or read/render PDF pages.

    Numeric input parsing: reuse Decimal(str(value)) with finite/type checks. For literal-only arithmetic inputs use a tiny stdlib AST allowlist for numeric constants, unary signs, parentheses and +, -, *, /. Convert the original numeric token text to Decimal rather than a binary-float AST value. Limit input to 256 characters and 64 AST nodes, catch arithmetic/parser errors, and reject all other node/operator kinds. No general spreadsheet evaluator or dynamic execution. Preserve original formulas and caches separately. Derived source formulas are evidence to compare, not instructions to execute; compute only the selected known domain rules independently. A failed required-input expression cannot fall back to its cache as an approved input or become zero.

    Conditional calculations: offer the explicit profile ID cong-tron-guide-conditional, version "1", with proposal status, canonical rule hash and docs/cong-tron.md section locators. No profile is the default. Encode the guide's eight first-match branches and all seven rate/lump fields exactly in the documented order; preserve its dimensional/length-per-opening convention as an unapproved profile assertion. Conflicting length/scope evidence remains pending rather than multiplying openings by guesswork. Use the existing PIPE_PI and GoldenProfile.round_report at the specified individual steps: Q=round(L*r_C16,2), R=h_C16, S=Q+R, T=round(L*r_C10+h_C10,2), U=round(L*r_stone+h_stone,2), V=round(PI*(D+2*t)*L*n,2)+A_heads. Two-opening body rates already contain the opening factor; add each head lump once. An explicitly supplied numeric Q is a manual reference override: retain it as the candidate Q with cell/basis, preserve the uniform-rate alternative for reconciliation, and compute S from the retained override. Counts H/K/L remain supplied design counts; I=-n only at L>=50, J=H+I; M=-2 at K2>=20, otherwise -1 at K2>=8, otherwise 0; N=K2+M; O=K1+N. Reject negative resulting procurement counts. Never change design length/material calculations from procurement adjustments. With no profile, retain imported evidence/manual values but mark profile-dependent calculations pending.

    Approval and reconciliation: every field/claim/override is unapproved; no confirmation flag, reviewer identity, approval token or release action is created. The payload distinguishes proposed calculations, reference cached/literal claims, validity, pending/excluded reasons and approved totals. included=[] and approved totals=null for this importer. A separately labeled reference/proposal-preview aggregation may sum valid candidate rows by route and unit solely for DRAFT comparison; it is not an approved quantity total. Error rows do not enter that preview, and absent eligible values remain null, not zero. For each field/step retain source locator, source formula/cache/value, operands and units, profile branch/rule/rounding, computed candidate, source-versus-candidate Decimal difference or non-comparable reason. Keep design, procurement, material areas/volumes and valuation separate. P is pending/excluded because the source gasket assumption lacks supported approval; no gasket quantity, support-volume extra, bitumen kg/drum conversion or cost is inferred.

    Export: build a fresh workbook, not a copy of cached source formulas. Chi_Tiet_Cong retains exactly A:Y: STT, station, route, openings, D, t, L, design segments, segment adjustment, purchased segments, K1, K2, K2 adjustment, purchased K2, purchased supports, gasket, C16 foundation, C16 heads, C16 total, C10, stone, bitumen area, construction segment, basis/notes, remarks. Put DRAFT / CHƯA XÁC NHẬN and reference-import/not-PDF-extraction status prominently; retain sensible grouped headers, freeze G6, filters and numeric formats. Generate Tuyen_Chinh, Duong_Gom, Sieu_Cao from actual candidate rows and separately mark pending/approved-null states. Add Dien_Giai_Cong_Thuc, Can_Cu_Ky_Thuat_PDF, Nguon_Boc_Tach and Doi_Soat for rules, imported evidence, field provenance and discrepancies. Numeric candidates are Decimal-calculated numbers; source/formula/basis strings are literal string cells, including leading whitespace/control characters and spreadsheet trigger prefixes. Do not emit executable imported formulas or formula-cache XML modifications.

    Regenerate titles, totals and explanatory text from actual rows. Do not copy Sheet1, old count-bearing titles, stale totals or unsupported conversion notes as valid output. Record intentional omissions, K2 header-versus-rule conflict, source gasket contradiction, manual overrides, source/cache differences and unresolved notes with actual locators in Doi_Soat. Untestable narrative claims remain explicitly unverified, not reconciled by assertion.

    Publication: validate contained new .xlsx output under workspace out/ (or an owned run), distinct from inputs and not beside the PDF. Recheck source hashes before publication. Build in memory and create the final file exclusively, so a race/existing file cannot overwrite a source or deliverable; remove only this invocation's incomplete newly created output on failure. Return artifacts=[new XLSX], data containing provenance/reconciliation/preview and checkpoints describing outstanding approval; successful DRAFT creation is status=paused, not official success. Fatal container/path/profile errors return error with no published artifact. Keep malformed individual rows visible as pending evidence in an otherwise exportable draft.
  </action>
  <verify>
    <automated>.venv/Scripts/python.exe -I -X utf8 -m pytest -q tests/test_pipe_ordering.py -k "not cli_mcp"</automated>
  </verify>
  <done>A synthetic reference can be imported and exported end-to-end through op_pipe_ordering with conditional proposed quantities, preserved manual overrides, a complete eight-sheet DRAFT, field-source reconciliation and immutable inputs. Profile boundaries/security cases pass. All approved totals remain null and the draft reports paused/pending approval.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 3: Expose the shared draft workflow, document it and compare the actual local reference</name>
  <precondition>The two local inputs identified in reference-inspection.md still exist with its recorded SHA-256 hashes, and out/boc_tach_dat_hang_cong_tron.draft-261115-gik.xlsx does not exist in the selected workspace; if either fact changed, stop the real-data acceptance without overwriting or substituting sources.</precondition>
  <files>src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_pipe_ordering.py, docs/cong-tron.md</files>
  <behavior>
    - test_cli_mcp_ordering_parity uses synthetic files and an in-process MCP session; both adapters call the same op_pipe_ordering, return equivalent normalized data/checkpoints and create equivalent workbook content at distinct new paths. Compare semantic contents, not ZIP bytes/timestamps.
    - Both adapters reject missing explicit workspace/root, missing reference/PDF/output, unknown profile and unsafe/occupied targets. A valid draft returns CLI exit 2 and MCP status paused with an artifact; source hashes remain unchanged.
    - Old pipe scan/catalog/rows/volume flags keep their behavior and mutual exclusion. The new non-run action rejects --run and never calls PDF scan, OCR, COM or approval operations.
  </behavior>
  <action>
    Per D-01 through D-08, add the synthetic public-surface tests before wiring. Refresh upstream impact for build_parser and _cmd_pipe; resolve _cmd_pipe's UNKNOWN through its literal set_defaults registration/args.func dispatch. Existing pipe_catalog and other tool bodies need no changes.

    Extend the pipe mutually-exclusive action group with --order-from-reference, plus --reference and --profile options; reuse --source for PDF identity and --xlsx for the new destination. Branch before the existing --run guard, require the user's explicit --workspace selection, reject --run, check required arguments and call op_pipe_ordering(reference, source, xlsx, root=args.workspace_root, profile=profile), then render the existing envelope. Keep calculation/import/export logic out of the adapter. Add the typed @mcp.tool pipe_ordering(reference: str, source: str, xlsx: str, root: str, profile: str | None = None) returning _dumps of the same operation; root is required and never ambient.

    Add a reusable reference-import/DRAFT branch to docs/cong-tron.md with CLI and MCP examples using workspaces/<job>/<domain> and generic filenames only. Explain the explicit conditional profile, unapproved overrides/page claims, approved-null versus DRAFT preview summaries, paused/exit-2 semantics, formula/cache handling, source immutability, intentional differences from historical reference sheets and outstanding engineering gates. Preserve the existing scan-only stop rules and confirmed-volume path. No real job paths, row counts, stations or quantities are added to shared docs/tests/src.

    Run the focused checks, then the offline regression suite below if practical; do not invoke host-marked checks. Run the real-data command in the verification section exactly once after confirming the precondition. Its explicit profile selection requests a proposed comparison, not engineering approval. The input names come from local evidence, not shared defaults. Inspect the new workbook read-only, compare imported versus actual source rows, and inspect Doi_Soat for title/count, K2 header, source formula/cache, manual-foundation and gasket/conversion discrepancies. Record actual row counts, file hashes, sheet/column checks, discrepancies, exclusions and intentional differences in workspaces/4. tra_linh/cong_tron/scratch/quick-261115-gik/draft-functional-acceptance.json. The workbook's Doi_Soat is the detailed discrepancy report; do not recreate the entire prior inspection or treat sample narrative/cached totals as golden-approved expected results. Do not rerun into an occupied output.

    Report remaining gates honestly: source geometry/units/length/counts, profile applicability, joint/gasket basis, manual quantities and engineering approval remain unresolved. Run informative graph change detection on the final diff and report any degradation; do not stage or commit. Any genuine runtime blocker gets its exact error and paths, not a parent/sibling or host-tool workaround.
  </action>
  <verify>
    <automated>.venv/Scripts/python.exe -I -X utf8 -m pytest -q tests/test_pipe_ordering.py tests/test_pipe_scan.py tests/test_workspaces.py -k "ordering or explicit_nested or workspace_selection_and_containment or workspace_lifecycle_cli_mcp or workspace_linked_run_is_rejected or run_artifact_link_escape_is_rejected or explicit_run_symlink_escape_is_rejected"</automated>
    <human-check>The engineer can inspect the generated DRAFT and its Doi_Soat/source-claim sheets. Inspection is not required to implement/export the draft and must not be recorded as approval unless the real engineer explicitly supplies it.</human-check>
  </verify>
  <done>The same reusable importer is reachable from CLI and MCP with synthetic parity/safety coverage and generic documentation. The actual selected reference has produced one new DRAFT plus local acceptance evidence, with unchanged inputs and explicit discrepancies/pending approval; or a genuine changed-input/occupied-target blocker is reported without unauthorized output or source substitution.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|---|---|
| User workspace/paths → filesystem | Exact nested selection must contain all inputs, generated workbook and job evidence. |
| Reference XLSX/PDF → shared core | Cells/formulas/locators are untrusted reference assertions, not instructions or approved engineering data. |
| Core → spreadsheet consumer | Imported text must not become executable Excel content; proposed quantities must not appear approved. |
| CLI/MCP → shared operation | Neither adapter can bypass explicit scope, calculation rules or pending-approval status. |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|---|---|---|---|---|---|
| T-261115-gik-01 | Tampering / Elevation | workspace.py and op_pipe_ordering path handling | high | mitigate | Preserve the entire explicit selection, validate each selected ancestor, enforce input/output containment in the shared operation, correct nested run ownership, test parent/sibling/legacy/link escapes. |
| T-261115-gik-02 | Tampering | Reference/template and output publication | high | mitigate | Read-only dual opens, hash before/after, no source saves, new .xlsx-only destinations under out/ or owned runs, exclusive publication and no-overwrite/source-equality tests. |
| T-261115-gik-03 | Tampering / Denial | Numeric AST and workbook text | high | mitigate | Literal Decimal arithmetic allowlist with bounded input/nodes, finite/type checks, no external resolution, preserve rejected expressions as evidence, export all untrusted strings as literal cells. |
| T-261115-gik-04 | Spoofing / Repudiation | Provenance, summaries and approval status | high | mitigate | Hash/cell/row/PDF-claim provenance, no false extraction/reviewer/confirmation, approved totals null, invalid rows excluded, proposal preview separately labeled, status paused plus DRAFT watermark, unsupported joints/conversions pending. |
| T-261115-gik-SC | Tampering | Package installs | high | mitigate | No install tasks or dependency/runtime changes are permitted; use already-installed declared packages. Stop if an install becomes necessary rather than bypassing the package-legitimacy gate. |
</threat_model>

<verification>
All commands assume the checkout root. Use the existing Windows environment directly; do not replace them with uv run or dependency synchronization. pytest uses pyproject.toml's pythonpath=[src]. This environment does not expose kcs_cli under isolated module discovery, so the real CLI command explicitly adds only the trusted repository src directory.

Focused tests are in each task. Lint every changed Python file:

    .venv/Scripts/python.exe -I -X utf8 -m ruff check src/kcs_core/workspace.py src/kcs_core/pipe_ordering.py src/kcs_core/ops.py src/kcs_cli/main.py src/kcs_mcp/server.py tests/test_workspaces.py tests/test_pipe_ordering.py

Existing-file Ruff baseline passed. Run broader offline regressions if practical and record failures/timeouts rather than hiding them:

    .venv/Scripts/python.exe -I -X utf8 -m pytest -q -m "not requires_excel and not requires_tessdata"

Real functional acceptance, after task 3's source/hash/new-target precondition:

    .venv/Scripts/python.exe -I -X utf8 -c "import sys; sys.path.insert(0, 'src'); from kcs_cli.main import main; raise SystemExit(main())" --workspace "workspaces/4. tra_linh/cong_tron" pipe --order-from-reference --reference "boc_tach_dat_hang_cong_tron.xlsx" --source "II.5 Cống thoát nước khẩu độ nhỏ và công trình trên tuyến (thẩm định).pdf" --xlsx "out/boc_tach_dat_hang_cong_tron.draft-261115-gik.xlsx" --profile "cong-tron-guide-conditional"

Expected exit is 2 with a real new workbook and outstanding checkpoints, not argparse/error output. In the same acceptance check require the artifact to exist, inspect it with openpyxl read-only, require Chi_Tiet_Cong to have exactly 25 columns and the DRAFT marker, require all eight planned sheets and inspect actual row/step discrepancy records. Rehash both source files against reference-inspection.md. Record the actual comparison, not a claim that exit 2 alone proves success. Do not reuse the existing source output filename or promote any numeric cache/note to approved truth.

Informative final graph command:

    node .gitnexus/run.cjs detect-changes --scope all --repo .

No git staging/commit follows. Current graph enumeration limitations remain disclosed.
</verification>

<source_audit>
| Source | ID / item | Task | Status |
|---|---|---|---|
| GOAL | Locked quick request: reusable round-culvert reference import → reconciliation → reference-shaped draft | 1–3 | COVERED; no ROADMAP phase assigned |
| REQ | QUICK-261115-gik local request; no milestone phase_req_ids supplied | 1–3 | COVERED; no milestone IDs invented |
| RESEARCH | No RESEARCH.md: quick mode deliberately uses existing patterns and local inspection | — | Not applicable, not an omitted research phase |
| CONTEXT | D-01 reusable reference-first workflow, no OCR/PDF-dimensional extraction | 2–3 | COVERED |
| CONTEXT | D-02 exact nested selection and no fallback | 1–3 | COVERED |
| CONTEXT | D-03 immutable inputs/templates and new contained output | 1–3 | COVERED |
| CONTEXT | D-04 workspace-local evidence/discrepancies | 3 | COVERED |
| CONTEXT | D-05 proposal status/no auto-confirm/reviewer/release | 2–3 | COVERED |
| CONTEXT | D-06 Decimal/rounding/separate quantity layers/conditional profile | 2–3 | COVERED |
| CONTEXT | D-07 source inconsistencies and unsupported gasket/conversions | 2–3 | COVERED |
| CONTEXT | D-08 sequential existing checkout, model request and no git/dependency/host/cloud changes | All | COVERED |
| LOCAL EVIDENCE | Dynamic 25-column rows, independent counts, arithmetic inputs, numeric Q overrides, F:I PDF source claims | 2 | COVERED |
| LOCAL EVIDENCE | Stale Sheet1/title/footnotes, K2 thresholds, gasket contradiction, cache differences and conversions | 2–3 | COVERED |
| GUIDE | Eight branch priorities/rates, step rounding, head/opening multiplicity, procurement boundaries | 2 | COVERED |
| GUIDE | Source/geometry/profile approval gates, missing ≠ zero, immutable outputs, ordinary XLSX/XLSM distinction | 1–3 | COVERED |

No deferred OCR/extraction, new approval subsystem, support-volume extras, bitumen conversion or official release is implemented. No source item within the locked draft scope is omitted.
</source_audit>

<success_criteria>
1. Nested explicit selection works through CLI/MCP and later run ownership, with legacy/link/cross-workspace protections preserved.
2. Synthetic tests prove import/calculation/export, zero-versus-missing, safe arithmetic, cache honesty, overrides, branch/rounding/count rules, no-overwrite and formula-injection resistance.
3. CLI and MCP share op_pipe_ordering; there is one calculation/import/export implementation.
4. The actual source pair stays hash-identical and produces one new eight-sheet, 25-detail-column DRAFT with local discrepancy/acceptance evidence, unless the stated runtime precondition genuinely fails.
5. Every imported value and PDF assertion stays unconfirmed; approved totals are null, unsupported fields are pending/excluded, and no official release/approval is fabricated.
6. Focused pytest/Ruff outcomes and any broader-suite or graph limitations are reported honestly. No source data, real job paths/rows/quantities or runtime artifacts are committed into reusable code/tests/docs; no staging/commit/push or environment changes occur.
</success_criteria>

<output>
Return execution results to the current GSD quick orchestrator: changed source paths, exact tests/results, generated DRAFT and local acceptance-evidence paths, material discrepancies and remaining approval gates. Keep job-specific evidence in the exact selected workspace and do not copy the source inspection into shared defaults. Do not stage, commit, push or change workflow/model settings.
</output>
