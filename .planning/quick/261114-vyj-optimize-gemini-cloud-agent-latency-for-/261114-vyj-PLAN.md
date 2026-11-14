---
phase: quick-261114-vyj
plan: "01"
type: execute
wave: 1
depends_on: []
files_modified:
  - GEMINI.md
autonomous: true
requirements:
  - QUICK-261114-vyj
estimate:
  tokens: 7000
  raw_tokens: 7000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "An AGY reader finds one concise advisory contract for personnel extraction and capability-dossier updates, including confirmed host controls, scoped evidence, supported read batching, and bounded corrections."
    - "Every existing route, missing-tool stop, verification safeguard, approval gate, immutable-source rule, and exact nested-workspace boundary remains unchanged."
    - "The guide describes content-free before/after measurement without claiming a measured speedup or treating unavailable model-only latency as known."
  artifacts:
    - path: GEMINI.md
      provides: "Canonical routing with one cloud-agent efficiency section"
      contains: "## Cloud-agent efficiency (advisory)"
  key_links:
    - from: GEMINI.md
      to: GEMINI.md
      via: "Efficiency guidance follows the workspace/guide/evidence steps and remains subordinate to the existing tool and safety boundaries."
---

<objective>
Reduce avoidable cloud-agent context, tool-turn, and correction overhead through one concise advisory block in GEMINI.md. This is documentation, not an enforced performance guarantee; actual host/model/effort and model-only latency remain unknown.

Purpose: Help personnel extraction and capability-dossier updates finish with less repeated work without weakening evidence, output acceptance, or human approval.
Output: GEMINI.md only. QUICK-261114-vyj identifies this quick request, not a roadmap requirement; no roadmap phase or requirement IDs were assigned.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
</execution_context>

<context>
@GEMINI.md
@CLAUDE.md
@.claude/CLAUDE.md
@.planning/quick/261114-vyj-optimize-gemini-cloud-agent-latency-for-/261114-vyj-RESEARCH.md

Discovery is complete in the supplied research; do not browse again. Work in the existing checkout, sequentially, without worktrees. No workspace is selected: do not inspect job files, host logs, or personnel content; do not run AGY, Word, Office, CAD, or a cloud benchmark. Do not change global/session configuration during this task. No Python/CLI/MCP refactoring, dependencies, generated scripts, new runtime commands, API integration, cache, OCR/local optimization, staging, commits, or pushes.
</context>

<tasks>

<task type="tracer">
  <name>Publish the cloud-agent efficiency contract in the canonical AGY guide</name>
  <files>GEMINI.md</files>
  <read_first>GEMINI.md; .claude/skills/gitnexus-impact-analysis/SKILL.md; .planning/quick/261114-vyj-optimize-gemini-cloud-agent-latency-for-/261114-vyj-RESEARCH.md</read_first>
  <action>
Before editing, follow the impact skill and run node .gitnexus/run.cjs impact "GEMINI.md" --direction upstream --repo . . Report the returned callers, processes, and risk accurately; warn before editing if HIGH/CRITICAL. If the document is absent from the graph or the verdict is UNKNOWN, use a bounded literal-reference search for GEMINI.md in tracked instructions and tests, then inspect the relevant reference only. Empty callers do not establish safety. Preserve all existing document text; add one section after the five workspace/guide/evidence steps and before the missing-tool subsection. Use the heading “Cloud-agent efficiency (advisory)” and approximately six compact bullets, roughly 250–300 words total:

1. Confirm the active IDE/CLI host/version and its current model/effort. With user agreement, use only session controls actually exposed by that confirmed host, appropriate to the required accuracy. State unknowns instead of inventing model IDs, flags, or assuming API parameters apply. This task changes no host settings.
2. Agree once on the goal, exact workspace, required personnel fields and source locators, output format/destination, content/layout/evidence acceptance, and missing-input or human-decision stops. Read the required workspace instructions/inventory, relevant shared-guide sections, and necessary approved evidence; narrow further reads to gaps or changes, never indiscriminately read all files or omit required evidence. Unverified personnel values remain unresolved proposals, not accepted facts.
3. Batch independent read-only operations only when the actual host and live tool schema support it. Keep dependent operations, Word/Excel/CAD writes, and approvals sequential. Reuse exposed tools and already-approved scripts only within their approved scope; this guidance grants no permission to generate a script or replace a missing tool.
4. Avoid repeated planning narration and full-output dumps. Retain a concise result with output paths, source references, checks, unresolved items, and next human decision; do not remove required audit evidence to save tokens.
5. Plan one document/layout pass, run the unchanged acceptance checks, and correct failures. After two failed correction passes on the same output, stop and report failed checks plus the decision needed. The bound is a stop condition, never permission to accept a failing document, skip approval, or evade Verification Required; it is not a total-turn cap.
6. For comparable, separately authorized before/after runs, record metadata only: confirmed host/model/effort or unknown, wall time, model turns if available, tool calls/repeats, correction passes, approval waits, and final acceptance. Include no personnel content or tool payloads. Report model-only latency as unknown unless actually exposed; advisory text alone establishes no measured speedup. Do not promote the reported duration/turn/script estimates into measured facts.

Keep every current route entry and existing paragraph unchanged, including missing-tool/schema checks, Verification Required anti-bypass, exceptional-script approval, source/output safety, Excel COM restrictions, calculation/audit rules, human decisions, and exact nested-workspace locality. Do not add a Word route or assume a particular Word tool. Make no test changes: the existing offline documentation contract is sufficient alongside a focused semantic diff review.
  </action>
  <verify>
    <automated>git diff --check -- GEMINI.md &amp;&amp; PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest -q --tb=short -p no:cacheprovider tests/test_workspaces.py::test_shared_guides_are_workspace_agnostic</automated>
    <human-check>Inspect git diff -- GEMINI.md: exactly one advisory section is added, no original lines are removed or rewritten, all six topics above are present, and no actual host acceptance or timing improvement is claimed. This is an offline documentation review, not a request to launch a host.</human-check>
  </verify>
  <done>One concise advisory section is reachable in canonical GEMINI.md, all original routing/safety text is intact, the existing offline guide-contract test passes, and live performance remains explicitly unmeasured.</done>
</task>

</tasks>

<threat_model>
ASVS level 1; blocking threshold high. Boundaries are shared instructions to agent actions, selected workspace to output destinations, and personnel evidence to measurement metadata. No new service, authentication, database, or executable interface is introduced.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261114-vyj-01 | Information disclosure | Measurement guidance | high | mitigate | Record counts/timing/settings only; exclude personnel content and tool payloads; inspect no job files or host logs in this task. |
| T-261114-vyj-02 | Tampering / Elevation of privilege | Efficiency guidance | high | mitigate | Preserve existing instructions verbatim; retain source immutability, workspace containment, sequential writes, human gates, and the verification stop; failed corrections never become acceptance. |
| T-261114-vyj-SC | Tampering | Package installation | high | mitigate | No package installations or dependency changes are authorized. |
</threat_model>

<verification>
The targeted existing test passed during planning: 1 passed in 0.29s using the existing Windows environment. Run it again after the edit; it checks shared-guide links, job-independent defaults, CLI examples, and MCP signatures without launching hosts. Review the small addition for semantic coverage and exact preservation of the rest of GEMINI.md. No performance measurement or guarantee is part of completion.

Multi-source coverage audit:

| Source | Item | Coverage |
|--------|------|----------|
| GOAL | Quick request: reduce cloud-agent repeated work, not local CPU/disk | Task 1: advisory contract in canonical routing |
| REQ | Quick constraints: GEMINI.md only; no runtime/config/refactor/host execution or commits | Task 1 and execution scope; no roadmap requirements supplied |
| RESEARCH | Confirmed host controls; concise contract; required narrow evidence; supported independent reads | Task 1, bullets 1–3 |
| RESEARCH | Approved-tool reuse; compact handoff; bounded verified corrections; metadata comparison and unknown model-only latency | Task 1, bullets 3–6 |
| RESEARCH | API/cache/Batch/OCR/local work excluded; approvals, source privacy, routing, and workspace boundaries retained | Task 1 scope and preservation review |
| CONTEXT | Prompt-locked safety/locality/sequencing and no unverifiable claims | Task 1; no separate CONTEXT.md or D-NN decisions supplied |
</verification>

<success_criteria>
- Only GEMINI.md is changed by implementation, through a single concise insertion.
- The existing offline documentation check passes and the focused diff preserves every current route and safeguard.
- Measurement guidance is usable on a later authorized comparable task without collecting personnel content or claiming an unobserved improvement.
</success_criteria>

<output>
Return the changed path, offline verification result, and the fact that cloud performance remains unmeasured to the quick-task orchestrator. Do not stage, commit, push, or modify user-owned planning/configuration state.
</output>
