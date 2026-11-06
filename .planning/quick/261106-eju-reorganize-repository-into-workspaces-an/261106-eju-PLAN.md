---
phase: quick-261106-eju
plan: "01"
type: execute
wave: 1
depends_on: []
autonomous: true
requirements: [quick-261106-eju]
requested_planner: sonnet
requested_executor: haiku
files_modified:
  - src/kcs_core/workspace.py
  - src/kcs_core/ops.py
  - src/kcs_core/dossier.py
  - src/kcs_core/template_map.py
  - src/kcs_cli/main.py
  - src/kcs_mcp/server.py
  - tests/test_workspaces.py
  - tests/test_run.py
  - tests/test_ops.py
  - tests/test_golden.py
  - tests/test_dossier.py
  - tests/test_office.py
  - .gitignore
  - README.md
  - GEMINI.md
  - .claude/CLAUDE.md
  - docs/cham-chuyen.md
  - docs/cong-tron.md
  - docs/cong-hop-hcds.md
  - docs/nen-duong.md
  - .planning/quick/261106-eju-reorganize-repository-into-workspaces-an/migrate-workspaces.py
files_deleted:
  - screenshots/2.png
  - screenshots/3.png
  - screenshots/4.png
  - screenshots/5.png
  - screenshots/6.png
  - screenshots/7.png
  - screenshots/8.png
  - screenshots/image.png
local_moves:
  - [templates, workspaces]
  - [out, workspaces/_legacy/out]
  - [runs, workspaces/_legacy/runs]
  - [scratch, workspaces/_legacy/scratch]
  - [screenshots, workspaces/_legacy/screenshots]
estimate:
  tokens: 58000
  raw_tokens: 58000
  tasks: 3
  confidence: low
must_haves:
  truths:
    - "CLI and MCP create and use runs inside the explicitly selected or containing job workspace, never by silently selecting a project or using repository-root runs."
    - "Missing/invalid workspace selection, escaping output paths and conflicting explicit run paths fail before job writes and retain the normal CLI/MCP error contract."
    - "Dossier select and fill use the same run-owned workspace for all three defaults, including explicit MCP run paths supplied from repository cwd; another project's template cannot satisfy a missing local template."
    - "The complete source tree is renamed, not recopied, to workspaces; historical root artifacts survive under _legacy with verified bytes and unchanged historical manifests."
    - "Shared domain guides and GEMINI work across jobs without importing one job's quantities, contractors or corrections; the original unique evidence remains locally archived."
    - "Source read-only rules, Decimal/golden behavior, manual approvals and the user's unrelated staged/dirty changes survive the reorganization."
  artifacts:
    - path: src/kcs_core/workspace.py
      provides: "Small stdlib workspace identity, relative-path and containment policy shared by adapters and dossier defaults."
    - path: tests/test_workspaces.py
      provides: "Two-workspace lifecycle, boundary, adapter-parity, dossier and migration-regression checks."
    - path: workspaces/_legacy/migration-261106-eju.json
      provides: "Local old-to-new mapping and pre/post preservation evidence; not a replacement run manifest."
    - path: README.md
      provides: "Workspace selection, path bases, runtime layout, legacy-run limitations and domain navigation."
    - path: GEMINI.md
      provides: "The single canonical Antigravity routing guide, with workspace-local destinations."
  key_links:
    - from: src/kcs_cli/main.py
      to: src/kcs_core/ops.py
      via: "Resolve --workspace once without chdir, canonicalize the selected run, and pass the selected root to op_start."
    - from: src/kcs_core/ops.py
      to: src/kcs_core/run.py
      via: "Validated workspace root passed as start_run's existing explicit cwd; keep the immutable run lifecycle."
    - from: src/kcs_mcp/server.py
      to: src/kcs_core/ops.py
      via: "Existing start(root=...) and explicit run paths use the same policy; no server-wide selected workspace."
    - from: src/kcs_core/dossier.py
      to: src/kcs_core/workspace.py
      via: "Resolve the default template search root from the run owner, not repository cwd or the workspaces container."
    - from: tests/test_office.py
      to: workspaces/1. chi_lang/13 Nghiem thu dot 13 Km30+087-Km32+000
      via: "Keep read-only local golden lookup reachable without starting Office during this task."
---

<objective>
Make workspace identity real in the running CLI/core/MCP paths, then safely rename the existing project data and replace job-bound shared instructions with reusable domain guides (D-01 through D-10 below).

This is one sequential quick-task plan, not a milestone change. Its requirement identifier is the quick request itself; no ROADMAP requirement is being invented or closed. Do not edit ROADMAP.md, STATE.md, project/global configuration or installed skills. Do not commit planning files.
</objective>

<execution_context>
Execute sequentially on the existing v1.4 branch with the requested haiku executor. All paths and commands below are relative to checkout root. The orchestrator must re-record isolation=none immediately before dispatch; the supplied base-check was shouldDegrade=true, fork-ref-unknown. Do not create a worktree, switch branches or change permanent harness settings to bypass that result.

No host, CAD, Office, PLD, GUI, OCR/photo processing, model download or upload is part of execution. Existing manual approval gates remain manual. Tests may create disposable synthetic data under pytest temporary directories; this is development verification, not a production workspace fallback.
</execution_context>

<context>
@.planning/quick/261106-eju-reorganize-repository-into-workspaces-an/261106-eju-CONTEXT.md
@CLAUDE.md
@.claude/CLAUDE.md
@.claude/skills/gitnexus-refactoring/SKILL.md
@.claude/skills/gitnexus-impact-analysis/SKILL.md
@pyproject.toml
@src/kcs_core/run.py
@src/kcs_core/ops.py
@src/kcs_cli/main.py
@src/kcs_mcp/server.py
@src/kcs_core/dossier.py
@src/kcs_core/template_map.py
@GEMINI.md
@docs/cham-chuyen.md
@docs/cong-tron.md
@docs/cong-hop-hcds.md

STATE.md was consulted as historical context only. Live inspection, not old milestone completion text, authorizes this scope. Discovery is Level 0: existing pathlib/argparse/operation-envelope/pytest patterns; no dependency change or external service work. Calibration returned factor=1, sample_count=0, confidence=low. Graphify is disabled; do not enable it. GitNexus is the available project graph.
</context>

<locked_decision_trace>
CONTEXT has unnumbered locked bullets. These local D-labels group those exact bullets for task traceability; they do not add or replace user decisions.

- D-01: A workspace is a project/job/batch, not a business category. Rename the complete templates tree; retain every child name and existing nested layout, including auxiliary collections. No compulsory input wrapper.
- D-02: CLI --workspace or containing-workspace inference; no implicit first/only workspace, no repository-root job writes without selection, invalid explicit selection never falls back. Help and parse-station remain data-free.
- D-03: One CLI/core/MCP path policy; preserve deliberate explicit-cwd core and explicit-run MCP use; reuse runs and MCP start(root=...), without process-global chdir or flags on every tool.
- D-04: State consistent relative-path bases and enforce traversal/symlink/junction, cross-workspace and absolute-output containment before writes. Per-user tool/model setup is not a job artifact.
- D-05: Evidence-led cleanup, including old history; preserve sources, deliverables, tests, audits, backups, locks, archives, .venv, .gitnexus and useful .planning. No blind deletion, reset, clean, stash or unrelated module reshuffle.
- D-06: Move unassigned root job artifacts intact into workspaces/_legacy; log old-to-new paths; keep manifests, hashes, approvals and recorded absolute paths unchanged. _legacy is historical, not an active workspace.
- D-07: Generalize current shared docs; preserve unique job evidence before replacement; retain cham-chuyen, cong-tron, cong-hop, hcds and road-embankment categories.
- D-08: GEMINI alone owns the Antigravity routing table. Preserve source-read-only, Decimal/audit, manual approval and Excel-COM-for-XLSM rules; no host access or uploads here.
- D-09: Respect requested models and sequential isolation. Preserve the exact unrelated index/worktree changes; graph impact before function edits, HIGH/CRITICAL warnings, UNKNOWN confirmation and complete detect_changes before every commit.
- D-10: Use the existing lifecycle and stdlib; no registry, new manifest schema, template generator, dependency, framework or new quantity engine.
</locked_decision_trace>

<assumption_delta_decision>
Primary noun: workspace (one project/job/acceptance batch).
Decision: promote. The former global templates directory is project data, not a second universal identity beside workspace. Template selection becomes a detail of the chosen workspace. Do not leave a templates-directory alias, global template fallback or all-workspace search. The semantic names template, templates_root and OCR glyph templates remain legitimate.
The assumption-delta query returned skipped=true, reason=phase_unresolved for this quick ID. This records the user's already-settled identity decision rather than claiming a negative detector verdict or asking again.
</assumption_delta_decision>

<live_grounding>
- HEAD observed at fd40af7 on v1.4. GitNexus was indexed at that HEAD; it reports only the two dirty cham files stale. Treat their graph context as approximate; do not reindex in a way that rewrites the user's staged instruction files.
- resolve_run has 84 direct callers, 185 transitive symbols in the supplied full impact and 27 process entries; risk CRITICAL. A fresh depth-one graph walk confirmed 84. The caller inspection found every resolve_run invocation outside its caller's existing try block. Merely adding a raising guard to the resolver would therefore break five-key error envelopes. Task 1 explicitly covers that fan-out.
- Existing MCP start already forwards root to op_start. start_run already validates inputs before creating cwd/runs, so retain it as the low-level explicit-root primitive rather than creating another lifecycle.
- Non-run job writers are CLI cham and pipe_catalog. Cham writes its three named sidecars inside day; pipe_catalog currently accepts an arbitrary xlsx destination. Eval/lift/dossier outputs already have run-containment checks; retain those stricter contracts.
- Three dossier defaults exist: ops._repo_templates_root, CLI --select, and dossier.fill_dossier. All must converge on run ownership, including when cwd is repository root.
- templates exists; workspaces does not. out, runs, scratch and screenshots exist. The eight screenshots listed in files_deleted are tracked; the other four move sources contain ignored local data. Their new paths must not be force-added or uploaded.
- The two local golden XLSMs are under templates/1. chi_lang/13 Nghiem thu dot 13 Km30+087-Km32+000/01 Ho so KCS/02 Dap nen K95 and 03 Dap K98. Both were found. test_fingerprint_live_regression passed, not skipped.
- .pytest_cache and .ruff_cache have the standard CACHEDIR.TAG signature and are confirmed generated caches. The root %SystemDrive% directory has a ProgramData child but its provenance is unresolved: it is not authorized for deletion or movement without further targeted inspection.
- No root README exists. The only current shared domain guides are the three referenced above. Root CLAUDE.md and AGENTS.md are already generic GitNexus instructions and are not edit targets.
- Offline baseline command, rerooted from the command actually run: PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -m pytest -q -p no:cacheprovider -m 'not requires_excel and not requires_tessdata' tests/test_cli.py tests/test_run.py tests/test_ops.py tests/test_kcs_mcp.py tests/test_dossier.py tests/test_golden.py — 154 passed in 10.87s, one read-only openpyxl WMF warning. New workspace tests and the one-shot migration script do not exist yet; create them in their owning tasks rather than claiming a pre-existing green check.
</live_grounding>

<tasks>

<task type="tracer" tdd="true">
  <name>Task 1: Prove workspace-owned run creation and resolution through CLI, core and MCP</name>
  <files>src/kcs_core/workspace.py, src/kcs_core/ops.py, src/kcs_cli/main.py, tests/test_workspaces.py, tests/test_run.py, tests/test_ops.py, tests/test_golden.py</files>
  <read_first>src/kcs_core/run.py; ops.py resolve_run/op_start and all 84 resolver callers; main.py _cmd_start/build_parser/main; server.py start; tests/test_run.py; tests/test_ops.py _fixture_run and standalone CLI start; tests/test_golden.py test_cli_ingest_volume; tests/test_kcs_mcp.py in-memory client pattern.</read_first>
  <behavior>
    - test_workspace_lifecycle_cli_mcp: in a temporary checkout containing workspaces/A and B, CLI explicit A and MCP start(root=B) each start a real CSV-backed run using a workspace-relative source name. Ingest/check through the existing paths, including a relative source argument through MCP from repository cwd, produces only that workspace's runs/artifacts; sources keep their original bytes. MCP calls leave cwd unchanged.
    - test_workspace_selection_and_containment: cover explicit vs inferred selection, nested cwd, two projects with identical run IDs, missing selection at repository root, invalid/nonexistent explicit selection, _legacy/container/repository/development directories, path traversal, mismatched --workspace A plus explicit run B, and escaping absolute/symlink/junction run paths. Refusal leaves both workspaces and root unchanged.
    - test_invalid_run_returns_error_for_all_ops: exercise the resolver's caller family with an invalid explicit run, supplying inert required arguments, and assert five-key error envelopes before writers or approval ledgers execute. Pin representative CLI and in-memory MCP failures too.
    - Data-free help and parse-station still work from root. Explicit external workspace roots and explicit external synthetic core run directories remain supported deliberately; no implicit arbitrary-cwd fallback is added to the CLI.
  </behavior>
  <action>
    Per D-01 through D-04, D-09 and D-10, first capture live git status, baseline staged diff and index entries under this quick directory, plus byte hashes of the dirty cham source/test files and unrelated sentinel. Those captures are development evidence, never commit inputs. Confirm there are no new competing changes in planned clean paths. Preserve all baseline additions/deletions, the dirty cham pair, unrelated debug note and sentinel. Do not touch root CLAUDE.md/AGENTS.md or .claude/skills.

    Bind GitNexus to this checkout. Before editing each existing function, run its upstream impact (including each resolver caller whose guard must change), report callers/processes/risk and inspect direct references. If stale-index handling blocks a reliable result, refresh with node .gitnexus/run.cjs analyze --index-only and verify that protected instruction files/index entries did not change; do not run an instruction-generating refresh. Reuse supplied impacts only for their already-inspected symbols. Warn on HIGH/CRITICAL; UNKNOWN requires a confirming literal search, not an all-clear. For repetitive guard-only edits, batch read-only graph calls and retain concise symbol/direct-caller/process/risk results instead of streaming repeated full graph JSON; inspect the direct routes and retain unresolved/truncation signals. Read only the necessary source ranges. The observed CRITICAL resolver risk is already disclosed, not a new user decision.

    Write the failing end-to-end test first, then implement one small workspace.py policy with pathlib and a dedicated WorkspaceError. Use existing directories, no registry/marker/manifest change. Define these rules concretely:
    1. Inside this checkout, an active workspace is an existing immediate job child of workspaces. Infer that child from nested cwd; never treat a category or nested input folder as a separate job. Reject the checkout root, workspaces container, _legacy and development trees. An explicit existing directory outside the checkout is also a supported workspace for the existing root/cwd APIs and synthetic callers; external roots require explicit selection, not an arbitrary cwd heuristic. No directory is created to make an invalid selection valid.
    2. Resolve --workspace itself against invocation cwd. Relative job inputs/day/template-search paths are based at the effective workspace; absolute read-only source inputs remain explicit inputs and retain existing validation/hashing. Relative run IDs resolve ONLY under workspace/runs. A relative explicit run path resolves against the selected workspace; also accept an explicit existing checkout-relative run path from repository cwd for deliberate CLI/MCP compatibility. Missing explicit paths never fall back to a different run-ID search.
    3. A valid explicit run path may supply its owning workspace when no --workspace is supplied: under this checkout its owner is the containing workspaces/job child, and the run must be under that job's runs directory. This lets MCP calls from repository cwd select a job per call. There is no MCP session-wide last-selected project. A supplied CLI --workspace takes precedence and rejects a run owned by another workspace. For existing low-level synthetic callers outside the checkout, accept an explicit existing run directory with run.json; derive its boundary from its runs parent when present, otherwise use the explicit synthetic run's parent. Do not trust historical manifest cwd to authorize filesystem destinations.
    4. Check lexical identity plus resolved containment, existing directory/file type, and Windows junction/reparse-point escape paths before writes. Require existing run.json for run operations; reject archived _legacy runs without calling verify_sources, since that could rewrite historical manifests. Check existing run artifact trees for reparse/symlink escapes, so a valid run path cannot redirect subsequent work/previews/staging writes outside its boundary. Use bounded filesystem inspection without reading source DWGs or following links. Preserve existing stronger per-run output restrictions. Return useful missing-selection/missing-run/escape messages, not tracebacks.

    Add the global CLI --workspace option (documented before the subcommand), resolve selection and normalize args.run once at main dispatch, and pass the selected root through _cmd_start to op_start. Keep parser construction and help free of filesystem writes. Exempt parse-station and existing per-user ocr status/setup commands from job selection, preserving setup's explicit confirmation gate; do not actually run setup or download models here. Use the shared helper to infer start's root only when appropriate. op_start must validate the effective workspace, resolve relative source entries against it, then pass that root as start_run's existing explicit cwd and convert workspace failures to the usual error envelope. Apply workspace-relative input normalization in the shared ops' existing path handling too, not just the CLI: source, dxf, summary_path, map_path, k_region, k_areas, envelope_json, upper_ref, override and hold-out source-list paths use the resolved run owner's workspace. Inspect whether optional arguments are file paths before converting them; leave JSON payloads, station/range IDs, approval IDs and per-user tessdata setup paths alone. Run-owned staged/pdf inputs and custom output paths stay run-relative under their existing run-containment gates. This makes MCP calls from repository cwd obey the same bases without adding per-tool workspace flags. Do not change start_run's manifest, input validation, hashing or no-write-on-invalid-source behavior.

    Change resolve_run to use the shared policy without a process-global chdir or mutable global selected workspace. Protect every affected op's resolver call with a narrow WorkspaceError-to-_error_envelope guard, before the operation body, preserving its previous validation order thereafter. All 84 calls are currently outside their existing try blocks: either move the resolution into a suitable existing try with that explicit catch or use the short local guard where no suitable try exists. Do not invent a generic operation dispatcher, monkey-patch exported functions or add workspace parameters to 84 tools. Test the fan-out, not just start/check.

    Update the small existing CLI fixtures that previously started in arbitrary tmp_path: select that temporary directory explicitly in the two test_ops starts and the test_golden start. For the test_run CLI bare-ID check, also make its temporary workspace explicit. Keep all numerical assertions, tamper locks and source validation intact. Existing explicit-run tests outside the checkout retain the compatibility contract above; do not weaken production checks to keep an old accidental fallback alive.
  </action>
  <verify>
    <automated>PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -m pytest -q -p no:cacheprovider tests/test_workspaces.py::test_workspace_lifecycle_cli_mcp tests/test_workspaces.py::test_workspace_selection_and_containment tests/test_workspaces.py::test_invalid_run_returns_error_for_all_ops tests/test_cli.py tests/test_run.py tests/test_ops.py tests/test_golden.py</automated>
  </verify>
  <done>A real CSV run is created and used end-to-end through both adapters within its selected workspace. Root/missing/escaping selection writes nothing; all affected op failures keep error envelopes. Existing numerical/source-lock tests pass. No change to cham.py, test_cham.py, source data, manifests or baseline index entries.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Close non-run destinations and make dossier select/fill workspace-identical</name>
  <files>src/kcs_core/workspace.py, src/kcs_core/ops.py, src/kcs_core/dossier.py, src/kcs_core/template_map.py, src/kcs_cli/main.py, src/kcs_mcp/server.py, tests/test_workspaces.py, tests/test_ops.py, tests/test_dossier.py</files>
  <read_first>ops.py op_pipe_catalog/op_host_probe/op_dossier_select/op_dossier_fill/op_eval_gold_sheet; main.py _cmd_pipe/_cmd_cham/_cmd_dossier; server.py pipe_catalog/dossier_select/dossier_fill; dossier.py fill_dossier; template_map.py select_template; pipe_scan.py write_catalog; lift.py _resolve_output and its existing containment gate; eval.py _refuse_eval_xlsx; cham.py run output names only. Do not edit the dirty cham implementation.</read_first>
  <behavior>
    - test_workspace_nonrun_writes: CLI and MCP catalog destinations stay in the same explicit/inferred workspace, including absolute and traversal attempts; repository-root calls without selection fail before PDF reading or workbook creation. Invalid cham day/sidecar boundaries fail before cham.run; a valid nested day is passed through unchanged. Use fakes, not real OCR/photos.
    - test_dossier_workspace_parity: A and B contain distinguishable same-class/range candidates. CLI select, core fill and MCP select/fill with A's explicit run from repository cwd all use A, including defaults. An A run never scans/uses B, _legacy or generated run outputs; explicit templates_root/template escapes are rejected. Missing A templates do not borrow B's.
    - Dossier tests use existing synthetic workbook/fingerprint fixtures and fake only the Office boundary for fill. Fingerprint, capacity, mapped-write, cell-diff, approval and source-immutability gates still run.
    - Run-relative eval/lift output escapes are refused through CLI and MCP. Existing per-user OCR diagnostic/setup semantics remain distinct and are tested without network or installations.
  </behavior>
  <action>
    Per D-03, D-04, D-08 and D-10, extend the proven shared path helpers rather than introducing another output lifecycle. Run fresh impacts before all additional function edits.

    Guard _cmd_cham in main.py before importing/invoking cham.run: resolve day against the selected workspace, require an existing contained day directory, and validate the three prospective sidecars cham.csv/cham-tong.csv/cham-fallback.txt including link escapes. Keep those sidecars in their existing day location. Preserve cham's overwrite refusal, glyph-template, OCR and GPU behavior; neither dirty cham file is an edit target. Use a fake cham.run in the new tests so no photo/model operation occurs.

    Guard op_pipe_catalog's output before pipe_scan.write_catalog or its source parser runs. Resolve a relative catalog xlsx against the selected workspace, enforce a new contained target, and retain all existing .xlsx/source-adjacency/no-overwrite checks. Reuse root as an optional workspace argument for this exceptional non-run operation and expose it only on MCP pipe_catalog; CLI _cmd_pipe supplies the already-selected workspace. MCP start's existing root and run-bearing tool signatures otherwise stay unchanged. Help/docstrings must explain root, output bases and the absence of ambient MCP selection. Keep the raw write_catalog calculation/parser unchanged.

    Bring op_host_probe's existing root override under the same validation: root selects an explicit workspace, a bare ID resolves in its runs directory, and an explicit conflicting run is refused. Remove the unchecked Path(root)/run escape route, preserving the observation/error envelope and every human-evidence field. Do not invoke a real host probe. Keep eval/lift/dossier custom output paths run-relative and under their existing stricter run gates; selecting a workspace does not permit those outputs elsewhere in that workspace. Relative CLI input normalization must not reinterpret such output arguments as workspace-relative.

    Unify all THREE dossier defaults. Replace the repository-bound helper with a workspace/run-aware template-root helper, using graph-aware rename preview/apply if renaming its symbol. Remove the CLI's independent fallback and pass args.templates through to op_dossier_select just as fill does. In both ops and direct fill_dossier, obtain the default from the explicit run's owning workspace using workspace.py, not current cwd. Avoid an ops-to-dossier import cycle: the common helper belongs in workspace.py. Validate explicit templates_root and template paths against that same workspace and supplied search root before opening candidates. A selected subdirectory is allowed within the workspace, but there is no fallback to workspaces itself, another job or historical templates.

    Keep template_map.select_template's existing fingerprint/capacity/class/range decisions. When traversing a workspace-default search root, exclude the workspace's runtime roots runs/out/scratch/logs/screenshots and refuse candidate symlinks resolving outside the search boundary; do not relocate or require a new wrapper for existing source folders. Apply containment to explicit candidates too, without bypassing fingerprint checks. Preserve semantic template APIs and OCR templates. Update the two existing old-global-default tests in test_ops and test_dossier to assert the new run-owned root/error behavior; retain meaningful assertions instead of deleting those tests or monkeypatching safety away.

    Add the parity/boundary tests before implementation, including interleaved calls for A and B from one MCP server instance and unchanged cwd. Use the in-memory MCP client pattern already in test_kcs_mcp. Assert all refused operations leave no new root/workspace files or approvals. Where Windows cannot create a real junction/symlink in tests, use a narrow filesystem/reparse detection double with an asserted escape result; never skip the boundary assertion.
  </action>
  <verify>
    <automated>PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -m pytest -q -p no:cacheprovider -m 'not requires_excel and not requires_tessdata' tests/test_workspaces.py tests/test_ops.py tests/test_kcs_mcp.py tests/test_dossier.py tests/test_pipe_scan.py tests/test_eval.py tests/test_lift.py</automated>
  </verify>
  <done>Cham and catalog cannot write outside the effective workspace; both transports share the same policy. CLI select, MCP select/fill and direct core fill have one workspace-derived default with real fingerprint/diff tests. Explicit paths cannot cross the selected boundary; numerical and approval behavior is unchanged. No real OCR, host, Office or network work occurred.</done>
</task>

<task type="auto">
  <name>Task 3: Rename data once, archive history and publish reusable workspace/domain guidance</name>
  <files>.planning/quick/261106-eju-reorganize-repository-into-workspaces-an/migrate-workspaces.py, .gitignore, README.md, GEMINI.md, .claude/CLAUDE.md, docs/cham-chuyen.md, docs/cong-tron.md, docs/cong-hop-hcds.md, docs/nen-duong.md, tests/test_workspaces.py, tests/test_dossier.py, tests/test_office.py; local renames templates to workspaces and root out/runs/scratch/screenshots to workspaces/_legacy; local archival destinations specified below. Only evidence-confirmed cache paths may be removed.</files>
  <read_first>.gitignore; current GEMINI.md and three domain guides; .claude/CLAUDE.md including all safety/GSD sections; test_dossier.py test_fingerprint_live_regression; test_office.py _templates_root/_main_templates_root/_golden_sample/_sample_xlsm; live source/target metadata and the baseline index captured in Task 1.</read_first>
  <action>
    Per D-01, D-05, D-06, D-07, D-08 and D-09, perform physical changes only after Tasks 1 and 2 pass. Implement a short one-use stdlib script under this quick directory, not an installed migration command or permanent framework. Run it from checkout root with Python isolated mode. Its fixed move list is the local_moves frontmatter; use actual current existence and no inferred ownership.

    Preflight ALL pairs before the first rename: templates exists, workspaces does not exist (including broken-link targets), no _legacy child collision, source/destination parents are same volume, and no link/junction boundary will redirect the operation. Reject existing targets; no merge, overwrite, copytree, cross-volume shutil.move fallback or retry that erases evidence. Missing optional historical root directories should be recorded as absent, not invented. Enumerate relative names/sizes and SHA-256 source bytes before the move, without following links or executing any source content; include separate hashes for historical run.json files and the eight tracked screenshots. Read ordinary data bytes only; never open a DWG through a host or geometry reader.

    Write the preflight/before record under this quick directory first, then use filesystem rename for templates to workspaces and the four root-artifact moves into workspaces/_legacy. Journal each successful old-to-new pair immediately; an I/O/lock failure stops with an honest partial-move record and no automatic deletion/rollback. Verify byte hashes, relative names and sizes at the new locations before claiming success. Publish the concise local record as workspaces/_legacy/migration-261106-eju.json, including historical-manifest hashes and a warning that absolute paths/approvals were not rebased. Provide concrete --apply and --check modes: after successful preflight run PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -I .planning/quick/261106-eju-reorganize-repository-into-workspaces-an/migrate-workspaces.py --apply. The script's --check reruns preservation assertions against the recorded ORIGINAL file set, allowing only explicitly recorded new docs/runtime files. Before applying to live data, add hermetic migration tests in test_workspaces using a tiny synthetic checkout: exact byte preservation including run.json and screenshots, no copy fallback, collision/symlink/out-of-volume refusal before any move, optional absent roots, and honest partial-move journaling on injected rename failure. Repeating --apply after a successful migration must refuse, not merge. Keep the script and record local and uncommitted; data is moved once, not duplicated to save space.

    Preserve the unique current guide content BEFORE rewriting it. Save byte-identical originals to these new, non-overwriting destinations after the data rename: docs/cham-chuyen.md to workspaces/4. tra_linh/xe_may/docs/cham-chuyen-history-261106-eju.md; docs/cong-tron.md to workspaces/4. tra_linh/cong_tron/docs/cong-tron-history-261106-eju.md; docs/cong-hop-hcds.md to workspaces/1. chi_lang/cong_HNCL/docs/cong-hop-hcds-history-261106-eju.md. Preserve the multi-job GEMINI.md and historical template/stack grounding in .claude/CLAUDE.md as originals under workspaces/_legacy/docs/shared-guides-before-261106-eju/. Check these owning trees exist before adding their docs; if live state makes ownership uncertain, archive that original under _legacy instead and record the actual mapping. Do not rewrite archived numbers/corrections, manifests or .planning history. Record archival original hashes and destinations in the migration record.

    Replace the root templates ignore entry with /workspaces/ and retain useful developer-cache/environment ignore rules. Never force-add private workspaces data. The eight tracked screenshot old paths become this task's explicit tracked removals only because their bytes are preserved at the recorded ignored destinations; retain their Git history. Do not absorb any pre-existing deletions. Other cleanup is evidence-led: .pytest_cache and .ruff_cache are confirmed generated and may be removed after testing; remove only inspected generated __pycache__ directories in source/tests, not anything inside .venv/.gitnexus/.planning. Do not delete scripts merely because the user's staged AutoLISP removal changes their apparent utility. For %SystemDrive% or any extra candidate, first inspect provenance and references: move intact to _legacy only if confirmed unassigned job evidence, delete only if proven disposable generated content, otherwise leave it and record unresolved ownership. No lock/backup/ZIP/source deletion based on names.

    Update live test lookups, not historical prose everywhere: test_dossier's real sample root and test_office's lookup helpers must use the migrated 1. chi_lang workspace and its preserved nested source tree. Keep both exact golden filenames reachable. Add test_local_sample_paths in test_workspaces to call the read-only lookup/fingerprint paths without invoking Office, assert the two known-present files resolve after migration and ensure the existing live fingerprint test does not become a skip. Leave committed numeric golden fixtures and semantic workbook/glyph template names alone. Host tests remain excluded for this execution; do not claim they ran.

    Write README.md describing shared src/kcs_core, kcs_cli and kcs_mcp; workspace=job identity; unchanged domain nesting; selection syntax and all path bases; examples from repository root with explicit --workspace and from nested workspace cwd; MCP start(root=...) followed by explicit returned run paths; the explicit external-root compatibility contract; fresh-run workflow; and _legacy historical/stale-path limitations. Link the shared domain categories and workspace-local history. Explain that .venv, .gitnexus and .planning are root development state, while new job out/runs/scratch/logs/screenshots belong inside the effective workspace. Do not add automatic folder scaffolding just to match the documentation.

    Rewrite shared docs as reusable contracts. cham-chuyen keeps the one-call/no-overwrite/sidecar/fallback/evidence/plate-dedup/time/formula rules, but job-specific shift assumptions, corrected timestamps, filenames and measured counts belong only in its archived job guide. cong-tron distinguishes catalog/confirmed annulus quantity/other components, requires source-backed dimensions, units and approvals, and never makes one job's material grades, coefficients, counts, PDF characteristics or procurement adjustments universal. Keep cong-hop-hcds as one guide with separate clearly linked cong-hop and hcds sections: confirmed visible-sheet scope, de-duplication, source locators, unit separation and formula-linked totals remain reusable; contractors, tax IDs, prices, contract IDs and approved job totals come from that workspace's sources/history, not shared defaults. Add docs/nen-duong.md for the existing K95/K98 source-confirmation, Decimal/rounding, AEA, lift approval, audit and dossier/Excel COM flow, with no new calculation behavior. Missing values remain missing, not inferred zero.

    Generalize GEMINI.md's canonical first-choice routing to all workspaces and link these domain guides. Remove fixed job/contract/path assumptions and root out/runs/scratch destinations; use selected workspace-local paths. Retain excel-mcp for ordinary workbook inspection, kcs/core for quantities/dossiers, autocad-mcp for future approved native CAD operations, no nested MCP, and no source saves. Tell agents how to supply explicit absolute host paths derived from the selected workspace when such work is separately approved, without invoking hosts here. Keep throwaway scripts separate from downloaded/untrusted input trees in the selected workspace's scratch directory; execute interpreters in isolated mode where they read untrusted data, not from input directories. Never blanket-clean a scratch directory containing audit evidence.

    Make the tracked .claude/CLAUDE.md current: replace historical single-sample framing/grounding with current multi-workspace source and pyproject-backed guidance, acknowledge existing skills/core/domain capabilities, and point to GEMINI for routing rather than duplicating its table. Preserve every safety, graph, GSD-workflow, source-read-only, Decimal/audit, manual-approval and XLSM-COM requirement, including the AutoLISP safety restriction without restoring the user's deleted files. Preserve unrelated profile-managed content. Do not modify .planning's source documents to regenerate this file.

    Extend test_shared_guides_are_workspace_agnostic with targeted assertions over the current README/GEMINI/domain guides: valid domain links, selection/path-base instructions, workspace-local runtime guidance, preserved safety instructions and absence of the inspected fixed job values from the shared guides. Exclude preserved local history and .planning from that assertion; do not ban the semantic word templates. Run all offline tests with host/tessdata markers excluded, explicitly report existing skips and verify the local fingerprint/sample coverage remains active.

    If the parent quick workflow makes implementation commits, before EACH one run node .gitnexus/run.cjs detect-changes --scope all --repo . and inspect its result; partial/truncated is not success and requires rerunning/repairing the check without modifying the user's instruction/config files. Stage exact task-owned code/doc/test paths and the eight task-owned screenshot removals only. Commit with an explicit pathspec excluding every baseline-staged path, the dirty cham pair, the sentinel, private workspaces and all .planning files; no bulk add. End commit messages with Co-Authored-By: Claude Code <noreply@anthropic.com>. Compare preserved baseline index entries/diff and dirty-file hashes afterward; do not unstage/reset/restore someone else's work. If a safe scoped commit cannot be formed, leave task edits uncommitted and report the blocker instead of absorbing baseline changes.
  </action>
  <verify>
    <automated>PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -I .planning/quick/261106-eju-reorganize-repository-into-workspaces-an/migrate-workspaces.py --check && PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -m pytest -q -rs -p no:cacheprovider -m 'not requires_excel and not requires_tessdata' tests/test_workspaces.py tests/test_dossier.py::test_fingerprint_live_regression && git diff --check fd40af7 -- src/kcs_core src/kcs_cli/main.py src/kcs_mcp tests/test_workspaces.py tests/test_run.py tests/test_ops.py tests/test_golden.py tests/test_dossier.py tests/test_office.py .gitignore README.md GEMINI.md .claude/CLAUDE.md docs/cham-chuyen.md docs/cong-tron.md docs/cong-hop-hcds.md docs/nen-duong.md screenshots</automated>
    <human-check>At the end, inspect the supplied move mapping and current generic guide navigation. No host/drawing/Office acceptance is implied or requested.</human-check>
  </verify>
  <done>templates is gone by same-volume rename; all original children/source bytes and archived root-artifact bytes are accounted for, historical manifests are unchanged, and _legacy is never active by default. Unique job evidence survives before shared-doc replacement. Both local golden sample lookups and live fingerprint regression execute without new skips. Shared docs cover all retained domains. Root stays free of new job artifacts; unrelated index/worktree state is preserved. Any unresolved cleanup candidate is named and retained, not silently deleted.</done>
</task>

</tasks>

<threat_model>
ASVS level 1; blocking threshold high. This is local filesystem/adapter work, not new authentication, database or remote-service work.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| CLI/MCP arguments to workspace/run identity | Untrusted paths must not choose another job or a global fallback. |
| Workspace/run paths to filesystem writes | Absolute paths, traversal, symlinks and Windows junctions can redirect artifacts. |
| Existing source/history to physical migration | Renaming must not overwrite, duplicate multi-GB data, alter manifests or erase unique evidence. |
| Typed tools to approval/numeric core | Path changes must not turn proposals into approvals or create a second calculation path. |
| Working tree/index to task commit | Unrelated staged deletions/additions and dirty OCR work are user-owned. |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261106-eju-01 | Spoofing | Workspace/run selection | high | mitigate | Task 1 explicit-selection precedence, run-owned identity, no first-project fallback, two-workspace and interleaved MCP tests. |
| T-261106-eju-02 | Tampering | Output/run/template boundaries | high | mitigate | Shared resolved/lexical containment, junction/reparse handling, existing run-artifact link inspection, custom-output gates, catalog/cham checks before producers; Tasks 1–2 refusal tests. |
| T-261106-eju-03 | Information disclosure | Dossier defaults and ignored workspace data | high | mitigate | Task 2 scopes all defaults/candidates to the same run owner; Task 3 ignores workspaces, excludes private archives from staging and performs no upload. |
| T-261106-eju-04 | Tampering | Migration and existing index | high | mitigate | Task 3 all-target preflight, same-volume non-overwriting rename, before/after byte hashes and journaling; preserve baseline index entries and isolate commit pathspecs. |
| T-261106-eju-05 | Repudiation | Historical run.json and job-guide evidence | high | mitigate | Task 3 byte-identical manifests and original-guide archives, honest old-to-new record, stale-path warning; Task 1 refuses active operations on _legacy. |
| T-261106-eju-06 | Elevation of privilege | Approval gates and native hosts | high | mitigate | Keep current approval/provenance checks and separate proposal/approve paths; only offline/fake-host tests, no native host/tool execution or auto-approval. |
| T-261106-eju-07 | Denial of service | Hashing large local trees | low | accept | Required read-only preservation verification may take longer than focused pytest runs; stream hashes, do not load/copy the complete tree, stop honestly on I/O errors. |
| T-261106-eju-08 | Tampering | Concurrent filesystem changes | low | accept | Local single-user execution, preflight and immediate destination checks reduce races; this task does not introduce a hostile multi-user filesystem service or promise an atomic multi-directory transaction. |
| T-261106-eju-SC | Tampering | Package installs | high | mitigate | No dependency, registry or package-install tasks. Use existing .venv, pytest and stdlib only; do not invoke package installation or model downloads. |
</threat_model>

<source_audit>
| Source | Item | Coverage |
|--------|------|----------|
| GOAL | Quick request: real workspace execution, cleanup/migration and reusable domain guidance | Tasks 1–3; all must_haves. No active roadmap phase is modified. |
| REQ | quick-261106-eju: explicit/inferred selection, safe outputs, shared CLI/MCP, default-template parity | Tasks 1–2; lifecycle, containment, all-op failure and dossier tests. No milestone requirement IDs were assigned to this quick task. |
| RESEARCH | None requested; --discuss-only quick mode | Not applicable. Inspected lifecycle, three template defaults, non-run writers, graph fan-out and local samples are explicitly planned instead of adding research scope. |
| CONTEXT | D-01 workspace identity and all existing children/layouts | Tasks 1 and 3; no source regrouping or input wrapper. |
| CONTEXT | D-02 selection, root failures, no automatic project search, data-free commands | Task 1 behavior and helper/CLI actions. |
| CONTEXT | D-03 common core, root/explicit-run compatibility, no global chdir | Tasks 1–2, existing start lifecycle and per-call MCP tests. |
| CONTEXT | D-04 path bases, traversal/link/absolute-output isolation, setup distinction | Tasks 1–2; README/GEMINI in Task 3. |
| CONTEXT | D-05 evidence-led cleanup and protected environment/history/backups | Task 3 preserves unproven candidates, removes only confirmed caches, never restores/absorbs staged AutoLISP changes. |
| CONTEXT | D-06 _legacy moves, old-to-new record, unchanged manifests and no duplication | Task 3 fixed rename list and preservation check. |
| CONTEXT | D-07 reusable docs, preserved job facts, all business categories | Task 3 original-guide archives, four shared guides and README navigation. |
| CONTEXT | D-08 canonical routing, numeric/source/Office/approval safety and no hosts/uploads | Tasks 1–3, source/audit regression and threat model. |
| CONTEXT | D-09 model requests, sequential isolation, baseline index/worktree and graph gates | execution_context; Task 1 pre-edit capture/impact; Task 3 complete pre-commit analysis and scoped commits only if invoked by parent. |
| CONTEXT | D-10 existing lifecycle, stdlib, no speculative machinery | Tasks 1–3; one small path helper and a local one-use migration script. |
</source_audit>

<verification>
Run from checkout root; do not sync/install dependencies or start hosts.

1. Run each task's automated check after its implementation. The migration --check is a read-only whole-data preservation check and can exceed the focused-test latency because the source tree is about 5 GB.
2. Final offline regression: PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -m pytest -q -rs -p no:cacheprovider -m 'not requires_excel and not requires_tessdata' tests. The existing dirty cham tests may run offline but their files/hunks must remain byte-identical. Report failures accurately; do not repair unrelated OCR/GPU code or add skips to manufacture a green run.
3. Explicitly rerun tests/test_dossier.py::test_fingerprint_live_regression and tests/test_workspaces.py::test_local_sample_paths. Both local golden XLSMs were present before migration, so disappearance/skip afterward is a regression, not an unavailable-fixture excuse. Office lookup helpers must resolve those paths without calling _require_excel.
4. Run the scoped fd40af7-based whitespace check from Task 3 (it covers task paths before or after an implementation commit and excludes the dirty cham pair), compare baseline staged entries/diff and dirty-file hashes, and confirm the task did not create repository-root out/runs/scratch/screenshots or write source files. Check the migration record accounts for every original path and preserves all historical manifest bytes.
5. No schema files/push, dependency installation or new external service capability is in scope. The active API coverage detector examined the written quick-plan scope and returned detected=false, signals=[] (exit 1 is its documented negative result); no coverage matrix is required. The assumption-delta result was skipped/phase_unresolved, not detected=false. Do not rerender or dispatch step hooks.
</verification>

<success_criteria>
- The two-workspace lifecycle and refusal matrix pass through the actual shared operations and both adapters; every newly used path is reachable by selection or an explicit supported run path.
- Non-run writes and all three dossier defaults obey the same effective workspace; no cross-job template/run fallback exists.
- The physical migration is complete and preservation-checked, or an actual I/O/collision failure is reported with an honest partial mapping rather than claiming completion.
- The shared guides are genuinely job-independent; all inspected unique job facts are preserved locally, categories retained, and GEMINI remains the only routing table.
- Numeric goldens, fingerprints, manual approvals, immutable manifests and all pre-existing user changes remain intact. No ROADMAP/STATE/config/global-skill edits or planning-file commits occur.
</success_criteria>

<output>
Return the implementation outcome to the parent quick workflow with test results, the actual migration-record location, any retained unresolved cleanup candidate and whether implementation edits were committed. Do not create or commit a phase/milestone update. Planning artifacts remain local; private workspace data stays ignored and is never uploaded.
</output>
