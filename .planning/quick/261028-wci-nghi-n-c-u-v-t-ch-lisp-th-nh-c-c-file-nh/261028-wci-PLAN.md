---
phase: quick-261028-wci
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - autolisp/hoang_566.lsp
  - autolisp/utils/core.lsp
  - autolisp/commands/trim.lsp
  - autolisp/commands/k98-side.lsp
  - autolisp/commands/bocat.lsp
  - autolisp/functions/registration.lsp
  - autolisp/screens/dialogs.lsp
  - autolisp/screens/quantities.lsp
  - autolisp/functions/geometry.lsp
  - autolisp/functions/sections.lsp
  - autolisp/functions/dap-sources.lsp
  - autolisp/functions/boundary-output.lsp
  - autolisp/commands/csv-export.lsp
  - scripts/check_cpdg_boundary.py
  - scripts/check_kl_export.py
  - scripts/check_h566_activex.py
  - autolisp/README.md
autonomous: true
requirements:
  - QUICK-261028-WCI
estimate:
  tokens: 38000
  raw_tokens: 38000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "All 483 original depth-zero defuns, ten command names and fourteen load-time forms retain their bodies and original order; only the entry loader and offline source acquisition change."
    - "The ordered module bytes reconstruct the original checkout exactly, and match the specified Git reference after its explicitly documented LF-to-CRLF checkout conversion; no original source snapshot is retained."
    - "The native loader supports an unambiguous APPLOAD-history location outside Support paths and an explicit root for ambiguous locations, preflights every module before any module load, and reports incomplete loads without claiming rollback. Native execution remains manually unverified."
    - "Every offline source consumer follows the actual ordered manifest, including the KL auxiliary scans and the ActiveX scan; layout checks detect missing, duplicate, unlisted, malformed and mis-encoded files."
    - "The DCL and geometry are unchanged, including DAP's fixed mandatory-source bound. All five regressions are rerun and their actual exit statuses, including existing failures, are reported."
  artifacts:
    - path: autolisp/hoang_566.lsp
      provides: "Unchanged APPLOAD entry path, one literal ordered *H566-MODULES* manifest, native location/preflight/load helpers"
      contains: "*H566-MODULES*"
    - path: autolisp/utils/core.lsp
      provides: "Original lines 1-149: common readers and original vl-load-com"
    - path: autolisp/commands/trim.lsp
      provides: "Original lines 150-1807: trim/low-line helpers, demos and DANHCAP"
    - path: autolisp/commands/k98-side.lsp
      provides: "Original lines 1808-2207: K98 side helpers and BIENK98"
    - path: autolisp/commands/bocat.lsp
      provides: "Original lines 2208-2850: box/packing helpers and BOCAT"
    - path: autolisp/functions/registration.lsp
      provides: "Original lines 2851-4050: station registration helpers and GIUAK98"
    - path: autolisp/screens/dialogs.lsp
      provides: "Original lines 4051-5373: gui-path, dialogs and snapshot helpers"
    - path: autolisp/screens/quantities.lsp
      provides: "Original lines 5374-6581: quantity reporting and H566 dialog loop"
    - path: autolisp/functions/geometry.lsp
      provides: "Original lines 6582-7608: geometry, seeds, boundary and zoom helpers"
    - path: autolisp/functions/sections.lsp
      provides: "Original lines 7609-8915: section/K98 helpers and H566DONGTK"
    - path: autolisp/functions/dap-sources.lsp
      provides: "Original lines 8916-9396: DAP source gathering, jobs and audit"
    - path: autolisp/functions/boundary-output.lsp
      provides: "Original lines 9397-10273: output, DAP validation, boundary worker and command wrappers"
    - path: autolisp/commands/csv-export.lsp
      provides: "Original lines 10274-11076: CSV helpers, CPDGX and final gui-snap-once"
    - path: scripts/check_cpdg_boundary.py
      provides: "Shared manifest-driven source reader and runnable --layout-only checks with optional --compare-ref proof"
    - path: autolisp/README.md
      provides: "Usage, ordered module map, maintenance checks, failure semantics and pending manual smoke procedure"
  key_links:
    - from: autolisp/hoang_566.lsp
      to: "The twelve manifest-listed modules"
      via: "Complete path preflight, then native load calls in literal manifest order"
    - from: scripts/check_cpdg_boundary.py
      to: autolisp/hoang_566.lsp
      via: "Parse the actual depth-zero literal *H566-MODULES* assignment; never maintain a second module list"
    - from: scripts/check_kl_export.py
      to: scripts/check_cpdg_boundary.py
      via: "ev.load_lsp_text() for load_source and every auxiliary whole-program assertion"
    - from: scripts/check_h566_activex.py
      to: "All manifest-listed program modules"
      via: "ev.load_lsp_text() before the existing whole-program scan"
---

<objective>
Tách AutoLISP thành các file theo trách nhiệm mà không thay đổi hành vi, hình học hay giao diện.

Keep APPLOAD at autolisp/hoang_566.lsp and leave autolisp/hoang_566.dcl byte-for-byte unchanged. Retain the research's twelve contiguous depth-zero slices as twelve smaller modules with meaningful folders and descriptive filenames. Do not coalesce them into larger files, create a file for each function, or add empty example folders.

Output: one native loader, twelve source modules, manifest-aware offline readers/checks, and concise usage documentation. QUICK-261028-WCI identifies this ad-hoc user request, not an invented ROADMAP requirement.
</objective>

<execution_context>
Use the GSD quick execution workflow supplied by the orchestrator. Execute these three tasks sequentially in the existing checkout and branch. All commands below assume the repository root.

Commit each completed code task atomically, staging only its listed files. End every task commit with Co-Authored-By: Claude Code <noreply@anthropic.com>. The orchestrator owns the final planning-artifact/STATE commit. Do not push, create branches/worktrees, modify workflow/configuration files, or launch review agents.
</execution_context>

<context>
@.claude/CLAUDE.md
@autolisp.md
@.planning/quick/261028-wci-nghi-n-c-u-v-t-ch-lisp-th-nh-c-c-file-nh/261028-wci-RESEARCH.md
@autolisp/hoang_566.lsp
@scripts/check_cpdg_boundary.py
@scripts/check_kl_export.py
@scripts/check_h566_activex.py

Scope authority is the live source and the user constraints, not stale STATE descriptions. No CONTEXT.md or project skill index exists for this quick task. No external dependencies, schema changes or new external-service integration are involved. Discovery uses the inspected gui-path, gui-snap-once, source readers and existing bounded parser/evaluator. Graphify is disabled; research reports no GitNexus index. Do not build an index as part of execution.

Calibration query returned factor 1, sample_count 0, confidence low. The estimate includes focused source reads, native-loader checks and the five offline regression runs, not a rewrite of the existing program.

## Final ordered module map

Line numbers refer ONLY to the original source at 052d9ce76485acd3f7e0148e86a011936a53c03d. Extract from original byte ranges, not subsequently shifted line numbers.

| Order | File | Original inclusive lines | Responsibility |
|---|---|---|---|
| 1 | autolisp/utils/core.lsp | 1-149 | Common readers and original COM bootstrap |
| 2 | autolisp/commands/trim.lsp | 150-1807 | Trim/low-line helpers, demos and DANHCAP |
| 3 | autolisp/commands/k98-side.lsp | 1808-2207 | K98 side helpers and BIENK98 |
| 4 | autolisp/commands/bocat.lsp | 2208-2850 | Box/packing helpers and BOCAT |
| 5 | autolisp/functions/registration.lsp | 2851-4050 | Registration helpers and GIUAK98 |
| 6 | autolisp/screens/dialogs.lsp | 4051-5373 | gui-path, dialogs and snapshot helpers |
| 7 | autolisp/screens/quantities.lsp | 5374-6581 | Quantity reporting and H566 dialog loop |
| 8 | autolisp/functions/geometry.lsp | 6582-7608 | Geometry, seeds, boundary and zoom helpers |
| 9 | autolisp/functions/sections.lsp | 7609-8915 | Section/K98 helpers and H566DONGTK |
| 10 | autolisp/functions/dap-sources.lsp | 8916-9396 | DAP source gathering, jobs and audit |
| 11 | autolisp/functions/boundary-output.lsp | 9397-10273 | Output, DAP validation, boundary worker and wrappers |
| 12 | autolisp/commands/csv-export.lsp | 10274-11076 | CSV export and final snapshot call |

These are the twelve researched safe slices, not a new module framework. Common readers remain before their original callers; shared globals, forward references, nested error handlers, comments and top-level effects are not relocated within the ordered program. Do not undertake the research's optional noncontiguous moves. Task 2's larger file list consists solely of repeated mechanical byte moves plus one manifest update; keep it atomic rather than letting a file-count heuristic force larger, unrelated modules.

## Measured baseline and preservation contract

The original checkout has 451,963 bytes, 11,076 CRLF lines, one UTF-8 BOM, 483 unique depth-zero defuns, ten c: commands, and fourteen depth-zero non-defun forms. The latter include the original vl-load-com, eleven demo guards, the cp error-state assignment, and final gui-snap-once.

IMPORTANT: raw git show at the reference returns 440,887 bytes with LF, not CRLF. Raw Git-blob bytes therefore do not equal checkout bytes even before extraction. Preserve CRLF in the Lisp modules. For the one-time proof, explicitly check the reference's actual newline convention, strip exactly one BOM from each module and the reference, and compare the joined bytes against the reference converted from LF to checkout CRLF. Also compare joined bytes converted back to LF against raw git show bytes. Permit no other transformation. Report this distinction; do not claim raw, unconverted streams matched.

Per-file conventions measured here: Lisp and DCL are UTF-8 BOM + CRLF; scripts/check_cpdg_boundary.py is UTF-8 without BOM + CRLF; scripts/check_kl_export.py and scripts/check_h566_activex.py are UTF-8 without BOM + LF. Preserve those existing conventions. The new README can be UTF-8 without BOM + LF.

All five baseline commands were executed against the original source. Do not repair or weaken these existing failures during extraction.

| Script | Baseline exit | Observed result |
|---|---:|---|
| scripts/check_cpdg_boundary.py | 1 | FAIL: the run label must be a local |
| scripts/check_kl_export.py | 0 | PASS, including case_dap_source_extent; about 233 seconds |
| scripts/check_low_line.py | 0 | PASS; about 8 seconds |
| scripts/check_h566_activex.py | 1 | AssertionError: native entity reader remains |
| scripts/check_h566_registration_perf.py | 1 | fixed_export_checks equivalence assertion: actual (1139, '4c01f4ece3005911c7c37523e092cc23be48aea6aee0968494699c85b57258e8'); expected 812 / older digest; about 244 seconds |

The legacy suites must retain their assertions and run normally, including their nonzero exits. Checks after an existing abort are not automatically passed. The new layout-only mode is a distinct targeted check, not a replacement or a way to relabel legacy failures.
</context>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Prove the entry-to-module loading path and migrate every offline reader</name>
  <precondition>The original source still matches the reference after the explicit LF-to-CRLF checkout conversion, and the reference is locally readable with git show; otherwise stop before extraction rather than overwriting changed work.</precondition>
  <files>autolisp/hoang_566.lsp, autolisp/commands/csv-export.lsp, scripts/check_cpdg_boundary.py, scripts/check_kl_export.py, scripts/check_h566_activex.py</files>
  <behavior>
    - A literal manifest in the real entry file controls both native load order and offline reconstruction; the old monolith without that manifest initially fails the new layout check.
    - A unique APPLOAD-history entry resolves a location outside Support paths, including spaces, Unicode and Windows separators; another installed copy cannot silently win.
    - All module paths are preflighted before the first load call. A later missing file causes zero module load calls.
    - A load returning nil is successful; a caught load error stops further loads, leaves the success flag false, and reports the failed file and possible already-loaded definitions.
    - Reload recomputes location/preflight and reloads modules; it does not clear or bypass the original GUI snapshot guard.
    - KL's main and auxiliary scans and the ActiveX scan receive actual module text, rather than a loader-only file that could make absence assertions pass vacuously.
  </behavior>
  <action>
First read the targets and assert the baseline precondition. Add the targeted --layout-only mode and failing loader/manifest tests to scripts/check_cpdg_boundary.py before replacing the monolith. Reuse strip_lisp, read_form, defun_span and the bounded evaluator; stub file lookup, registry access and load at the native boundary. Do not build a general Lisp interpreter or execute host calls.

For this first runnable slice, MOVE the complete original byte body into autolisp/commands/csv-export.lsp, with one BOM and unchanged CRLF bytes. Replace autolisp/hoang_566.lsp with the real native loader and a single standalone, depth-zero, quoted string-list assignment to *H566-MODULES*, initially listing commands/csv-export.lsp. There is only one owner of the original body, not a retained backup. Task 2 extracts the first eleven consecutive slices from this residual file and leaves the final CSV suffix in place; Task 3 verifies and documents the complete layout. Each task leaves a usable complete program. Use byte slicing/write_bytes for moved content, not an editor's newline or encoding conversion; add no module headers.

Use new private h566-loader-* helper names, checked against existing defuns. Bootstrap vl-load-com before registry/product-key access; retain the original vl-load-com inside the extracted body. Resolve the entry folder using the inspected gui-path APPLOAD-history mechanism plus findfile, but NOT its fixed-install-folder priority. Collect matching existing hoang_566.lsp candidates from the current product/profile history and named lookup, normalize/deduplicate Windows paths without discarding Unicode, and select only an unambiguous location. Do not assume history numbering proves recency. If valid locations conflict, report ambiguity and require an explicit *H566-LOAD-ROOT* override supplied by the user; the override is a checked folder input, not a persisted or automatically rewritten host setting. If location is unavailable or the registry cannot establish it safely, explain the explicit-root remedy. Never silently reuse a cached root or fall through to another installation to conceal a missing module in the selected root. Do not add a bootstrap file picker or use a speculative Common Lisp load-path variable. History publication timing is a native assumption, not an offline-proven fact: document it and require the explicit-root route if the active location cannot be established. These native calls must only be stubbed during execution of this offline plan.

Use the one manifest for exact ordered native loads. Validate relative module entries and construct absolute load arguments from the resolved root, retaining Unicode and accepting native Windows separators. Preflight EVERY manifest path before calling load on ANY module. Reset *H566-LOAD-OK* on every entry invocation and set it true only after all module loads finish. Catch each load error, stop immediately, and name both the file and native error. Do not treat nil as a load error. Explain that earlier definitions/side effects and old commands may remain after a mid-load error; do not claim transactional rollback, clear old commands, or print successful completion. Leave the original GUI globals and gui-snap-once body/placement unchanged. Do not call drawing commands from the loader. Do not change security or search-path settings; any native trust denial is reported for a later human decision.

Implement load_lsp_text(entry=SRC) in scripts/check_cpdg_boundary.py. Read and validate the actual entry, parse exactly one literal depth-zero *H566-MODULES* assignment using the existing parser, reject computed/malformed manifests, and return module bodies joined in manifest order with precisely one leading BOM removed per file. Reject empty lists, duplicate Windows-equivalent paths, absolute/traversing/non-Lisp entries, paths escaping the entry tree, missing files, wrong encoding/newlines, incomplete strings and unbalanced forms. Enumerate files only to detect unlisted Lisp files; never use enumeration order for reconstruction. Account for the entry separately, and inspect recursively under autolisp so a newly introduced directory cannot evade the agreement check. Provide entry-path injection for temporary-layout tests, not a duplicate list argument. Preserve the normal script entry behavior without --layout-only; its existing assertions must still execute.

Route check_cpdg_boundary.main's program read through that helper. In scripts/check_kl_export.py replace load_source's direct source acquisition and case_ltq_shape_normalize's whole-program read, AND migrate the four additional SRC.read_bytes absence checks currently near lines 6920-6922 and 7359 to the same assembled text. Retain the assertions themselves. In scripts/check_h566_activex.py replace its initial monolith read with ev.load_lsp_text() and retain the complete existing scan. check_low_line.py and check_h566_registration_perf.py already consume kl.load_source and need no edits. Search all callers/read sites to confirm none still treats the new entry loader as the whole program.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only</automated>
  </verify>
  <done>The targeted check runs the actual loader helpers with offline host-boundary stubs and passes the single-module path, root resolution, preflight, failure and reload cases. All offline consumers reconstruct the original complete program from the authoritative entry manifest. Native AutoCAD remains untested.</done>
</task>

<task type="auto">
  <name>Task 2: Mechanically extract all twelve researched source slices</name>
  <files>autolisp/hoang_566.lsp, autolisp/utils/core.lsp, autolisp/commands/trim.lsp, autolisp/commands/k98-side.lsp, autolisp/commands/bocat.lsp, autolisp/functions/registration.lsp, autolisp/screens/dialogs.lsp, autolisp/screens/quantities.lsp, autolisp/functions/geometry.lsp, autolisp/functions/sections.lsp, autolisp/functions/dap-sources.lsp, autolisp/functions/boundary-output.lsp, autolisp/commands/csv-export.lsp</files>
  <action>
Read the Task 1 residual module and retain its complete original body bytes in memory. Extract the first eleven slices into the exact files and inclusive original line ranges specified by the Final ordered module map above: core 1-149; trim 150-1807; k98-side 1808-2207; bocat 2208-2850; registration 2851-4050; dialogs 4051-5373; quantities 5374-6581; geometry 6582-7608; sections 7609-8915; dap-sources 8916-9396; boundary-output 9397-10273. Shorten autolisp/commands/csv-export.lsp to the twelfth slice, original lines 10274-11076. Use the retained original bytes rather than applying original line numbers to a file already shortened by an earlier extraction. Verify every cut at depth zero using the existing parser before writing. Keep one BOM per file and preserve every byte after that one BOM; add no headers, formatting changes, renamed functions or individual-defun moves.

Replace ONLY the entry's literal manifest with these twelve paths in exactly the table order, relative to autolisp. Do not alter loader logic, add another module list to Python, concatenate files by enumeration, or leave an extra full-source copy. These are repeated mechanical moves in one atomic extraction task, not independent feature implementations; retain all twelve smaller files despite the larger file count.

After writing, assert that reconstruction through the actual manifest equals the retained Task 1 body bytes exactly, with one BOM stripped per module. Verify all 483 original depth-zero defuns and fourteen original non-defun forms retain their order; nested error handlers are not additional depth-zero definitions. Preserve every command, shared global, demo side effect, original COM bootstrap and final gui-snap-once. Preserve DAP source identity, filters, mandatory Taluy/bottom inclusion and the first fixed bc-union(out) after those sources are inserted; do not modify any source geometry, seed, validation, diagnostics, cleanup or existing test assertions.

Run the targeted layout check before the atomic task commit. The complete program remains reachable through the unchanged APPLOAD entry and the shared offline reader. Do not run or approve APPLOAD.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only</automated>
  </verify>
  <done>The twelve-entry manifest reconstructs exactly the same program bytes as Task 1. All twelve researched ranges exist as separate balanced files at the specified paths, and csv-export owns only the final contiguous suffix. No reader has a parallel hard-coded list, and no original body/form/order has changed.</done>
</task>

<task type="auto">
  <name>Task 3: Finish layout checks, prove preservation and document supported loading</name>
  <files>scripts/check_cpdg_boundary.py, autolisp/README.md</files>
  <action>
Verify Task 2's final twelve-module layout against the exact ordered module map. No further source moves or loader changes belong to this task. Keep all original module bodies and autolisp/hoang_566.dcl unchanged. In particular, preserve DAP's source identity, source filters, mandatory Taluy/bottom inclusion, fixed peer-search extent, seed, validation, diagnostics, cleanup and geometry; retain the first bc-union(out) after mandatory-source insertion in cp-dap-pt and the existing case_dap_source_extent assertion/body unchanged.

Complete the targeted layout/loading tests in scripts/check_cpdg_boundary.py using stdlib temporary directories and the real entry/helper definitions, not an independently recreated loader algorithm. Cover the real final layout plus mutations for a missing late module, repeated/case-equivalent manifest entry, duplicate depth-zero defun, unlisted Lisp file in a nested folder, invalid/traversing entry, malformed manifest, unbalanced module, incomplete string, absent/duplicate BOM, non-UTF-8 bytes and LF/lone-CR violations. Assert module execution order from the parsed actual manifest; missing-module preflight must record zero load calls. Check load errors in a later module stop subsequent loads, success flags reset on reload, nil load returns remain successful, conflicting installation candidates refuse rather than pick a stale copy, and the original gui-snap-once guard is not reset. Keep tests bounded and explicit about their offline nature.

Add optional --compare-ref REF support to the layout-only check. Read git show REF:autolisp/hoang_566.lsp as binary through subprocess, validate its BOM/newline style, perform the explicit checkout/reference comparisons described above, and compare the ordered original depth-zero defun inventory and all non-defun forms. Run this proof with 052d9ce76485acd3f7e0148e86a011936a53c03d. Require all 483 original defuns, ten commands and fourteen original non-defun forms in the same order for THIS proof; distinguish the new loader's private definitions/bootstrap from the original program. Report mismatch locations and nonzero exit on failure. Default layout checks must not consult the old commit, impose a permanent old-source digest/count freeze, or require an inventory snapshot. Do not commit a second monolith or an extraction framework.

Create autolisp/README.md because no suitable existing README was found. Document the final ordered module map, preserved shared-global/call-time semantics, deploying the entire autolisp tree with the existing adjacent DCL, APPLOAD at the unchanged entry, root-discovery ambiguity and the explicit override, Unicode-capable AutoLISP engine expectations, and reload behavior. Explain all-path preflight versus unavoidable partial definitions after a runtime load error. Document trust as a manual host policy decision, including module subfolders where applicable; do not prescribe disabling protection or modify host settings. Include the repeatable layout-only command, the optional one-time compare-ref command with its explicit newline distinction, and the five regression commands. State the known baseline failures honestly.

Run ALL five research regression commands independently, preserving output and each exit status; do not chain them so the first existing failure skips the rest. Allow adequate time: KL and registration/performance each took roughly four minutes before this change. Require KL/low-line to remain passing and the other three to reproduce only their measured failures; any new failure or differing equivalence data must be investigated as an extraction/reader regression, not re-baselined away. Do not edit geometric source or existing assertions to turn old failures green. Record failures and checks not reached in SUMMARY and the final handoff. Check the DCL against the reference and git diff --check. Commit only the task's source/documentation files after the new layout/preservation checks pass and baseline parity is accounted for; native smoke remains pending, not an invented approval or an execution-blocking checkpoint.
  </action>
  <verify>
    <automated>uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only --compare-ref 052d9ce76485acd3f7e0148e86a011936a53c03d</automated>
    <automated>git diff --exit-code 052d9ce76485acd3f7e0148e86a011936a53c03d -- autolisp/hoang_566.dcl</automated>
    <automated>git diff --check 052d9ce76485acd3f7e0148e86a011936a53c03d -- autolisp scripts/check_cpdg_boundary.py scripts/check_kl_export.py scripts/check_h566_activex.py</automated>
  </verify>
  <done>The final twelve-module layout and all negative/loading cases pass offline; the one-time reference proof preserves all original bytes under the documented checkout conversion, all 483 original defuns and load-time order. DCL is unchanged. The five legacy commands have individually recorded outcomes matching the baseline, and README describes manual native verification without claiming it occurred.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

ASVS L1; security_block_on=high. No package installations or new dependencies.

| Boundary | Description |
|---|---|
| APPLOAD/history/search results to executable files | Registry history and search results can identify a different installed copy or an unavailable location. |
| Manifest/path input to native load | A malformed or escaping entry can load the wrong file or create avoidable partial execution. |
| Extraction and offline reader to engineering behavior | Lost code, reordered forms or loader-only scans can conceal source changes. |
| Offline evidence to native acceptance | Python stubs do not establish AutoCAD path, security, geometry or GUI success. |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|---|---|---|---|---|---|
| T-261028-wci-01 | Spoofing | h566-loader root resolution | high | mitigate | Task 1 rejects conflicting existing locations, validates explicit root input and tests history-only/Unicode/stale-copy scenarios; no legacy fixed-folder preference or cached-root trust. |
| T-261028-wci-02 | Tampering | Manifest and module path handling | high | mitigate | Tasks 1/3 enforce one literal manifest, relative contained paths, duplicate rejection, all-path preflight and negative layout cases; native loads use only that order. |
| T-261028-wci-03 | Tampering | Original AutoLISP engineering bodies | high | mitigate | Tasks 2/3 use contiguous byte extraction and exact before/after equality; final compare-ref proof and unchanged DAP regression protect source bounds and form order. |
| T-261028-wci-04 | Repudiation | Mid-load errors and stale definitions | medium | mitigate | Task 1 resets the load result, stops at the first error and names incomplete state without rollback claims; Task 3 documents recovery and preserves failure evidence. |
| T-261028-wci-05 | Tampering | Offline validation source coverage | high | mitigate | Task 1 redirects all six KL read sites and the ActiveX scan to assembled module text; Task 3 reruns every suite and reports existing nonzero exits without weakening assertions. |
| T-261028-wci-06 | Elevation of privilege | Native loading security | high | mitigate | Loader never changes security/trust/search settings, executes drawing commands or chooses another copy to bypass failure; manual native checks remain outside agent execution. |
| T-261028-wci-SC | Tampering | Package installation surface | high | mitigate | No installs, dependency edits or lockfile changes are authorized. Stop if execution introduces a package requirement rather than bypassing the package-legitimacy gate. |
</threat_model>

<verification>
1. Run the targeted --layout-only check after each task. Its native calls are stubs; it proves file layout and loader control flow, not AutoCAD execution.
2. Run the final optional --compare-ref check, recording the explicit LF/CRLF conversion, source counts/order, and exact comparison result. Do not retain the original body elsewhere.
3. Run each legacy command below separately and record every exit status, including the three measured failures. A nonzero status is never silently converted to a pass. The first and fourth scripts currently abort before all their later checks; record that limitation. The registration/performance script also aborts at its recorded digest assertion.

- uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
- uv run --no-sync python -X utf8 scripts/check_kl_export.py
- uv run --no-sync python -X utf8 scripts/check_low_line.py
- uv run --no-sync python -X utf8 scripts/check_h566_activex.py
- uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py

4. Confirm case_dap_source_extent still executes through the manifest-loaded real defuns, preserving both source orders, the analytical ROAD qualification and exclusion of frame-bait/outside peers. Confirm no changes to autolisp/hoang_566.dcl or unrelated source files.
5. Confirm the final diff contains only loader/extraction, reader/layout-check and README changes. Do not change existing expected digests or functional assertions. Preserve per-file BOM/newline conventions and run git diff --check.

<human-check>
PENDING MANUAL, NON-BLOCKING FOR THIS OFFLINE REFACTOR: only a human in their own AutoCAD session may APPLOAD the entry by absolute path outside Support paths, using a full tree in a Unicode/space-containing folder and existing security policy; then exercise H566, reload, and the existing DAP case on a disposable drawing copy. Verify module resolution, Vietnamese DCL, retained snapshot state and unchanged DAP geometry/Undo. A missing-module check should be performed only in a separate disposable deployment tree. No agent GUI/MCP/COM actions, drawing reads/edits, security changes or automatic approval are authorized. Report not run until actual human evidence exists.
</human-check>
</verification>

<source_audit>
| Source | Item | Coverage | Status |
|---|---|---|---|
| GOAL | User request: research and split Lisp into smaller descriptive files/folders | Tasks 1-3; twelve contiguous modules plus stable entry | COVERED |
| REQ | No phase_req_ids assigned to this ad-hoc quick request; QUICK-261028-WCI is its local trace identifier | All tasks; no ROADMAP/REQUIREMENTS mutation | NOT APPLICABLE to phase requirements |
| RESEARCH | Twelve depth-zero safe ranges; original code/order, BOM/CRLF and ten commands | Task 2 retains every range as a separate descriptive file; Task 3 compare-ref proof | COVERED |
| RESEARCH | Stable APPLOAD entry, DCL adjacency, snapshot/reload behavior | Tasks 1/3; original gui-path and gui-snap-once bodies unchanged | COVERED |
| RESEARCH | APPLOAD-history fallback, Unicode paths and trust/error handling | Tasks 1/3; explicit ambiguity refusal and preflight strengthen the researched outline | COVERED |
| RESEARCH | Shared manifest, all offline consumers and DAP preservation | Tasks 1/3, including four additional live KL scans found during planning | COVERED |
| RESEARCH | Inventory, load-time and concatenation preservation checks | Task 3 derives inventory/order from git show for the one-time proof; no permanent inventory/hash freeze | COVERED |
| RESEARCH | Repeatable missing/duplicate/unlisted/syntax/encoding checks and all five regressions | Tasks 1/3; baseline failures remain visible | COVERED |
| RESEARCH | Native assumptions A1-A3 | Task 3 documentation/manual check; offline-only status explicit | COVERED as pending native evidence |
| CONTEXT | No CONTEXT.md/D-XX decisions supplied; locked constraints are in the planning request | Task actions and verification cover mechanical-only scope, stable entry/DCL, safe loader, no hosts/config/dependencies, honest failures, documentation and atomic source commits | COVERED |

Excluded as directed: optional noncontiguous rearrangement, functional/geometry fixes, old-failure repairs, host automation, new dependencies, extra frameworks, full-source archives, permanent baseline freezes, empty example folders, reviews and ROADMAP/config changes.
</source_audit>

<success_criteria>
- One final authoritative ordered manifest loads/reconstructs the twelve specified smaller, descriptive files, and all original program bytes/order are preserved under the explicit Git checkout newline convention.
- All native-loader location/preflight/error/reload checks pass using the actual helper definitions with offline boundary stubs; errors never imply rollback or bypass security.
- All offline consumers inspect the extracted program, the maintainable layout check passes, and all five legacy outcomes are individually reported without hiding the existing three failures.
- DAP geometry and mandatory-source extent, the DCL, command bodies and original top-level side effects are unchanged.
- README explains usage/maintenance and pending native smoke; no host success is asserted. Only task-owned source/docs are committed, with the required footer; no push or workflow-state/config/ROADMAP edits.
</success_criteria>

<output>
Create .planning/quick/261028-wci-nghi-n-c-u-v-t-ch-lisp-th-nh-c-c-file-nh/261028-wci-SUMMARY.md during execution. Include task commit IDs, final module map, one-time byte/form-preservation proof with the LF/CRLF distinction, layout/loading-case results, each legacy command's exit/failure outcome, and native APPLOAD/H566/DAP status as pending manual. Leave final planning/STATE staging and commit to the orchestrator.
</output>
