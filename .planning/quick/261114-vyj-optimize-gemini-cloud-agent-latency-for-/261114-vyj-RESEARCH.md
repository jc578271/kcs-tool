# Quick 261114-vyj: Optimize Gemini Cloud-Agent Latency — Research

**Researched:** 2026-11-14 · **Domain:** Antigravity/Gemini cloud-agent workflow · **Confidence:** MEDIUM for documented controls; LOW for diagnosing this run without logs.

## User Constraints

- Target cloud-agent time, not local CPU/disk/OCR/PDF speed. [CITED: task scope]
- The 38m15s duration, ~34m cloud estimate, >40 tool steps, and >15 scripts are uninstrumented user estimates, not measured breakdowns. [ASSUMED]
- No workspace selected: do not inspect personal/job files, inventories, or host logs; do not run Word/Office or call Gemini. Do not send dossier or private repo content to web search. [CITED: task scope]
- Existing checkout only; write this artifact only. No production/config edits, commits, delegation, or worktrees. No speedup claims without measurement. [CITED: task constraints]
- Preserve routes, provenance, approvals, immutable sources, workspace locality, live tool-schema checks, and “Verification Required.” [VERIFIED: `GEMINI.md:20-24,58-64`]

## Summary

Actual Antigravity host/version, Gemini model/effort, task trace, and timestamps are unknown; the reported “34 minutes of cloud reasoning” is a hypothesis, not an instrumented finding. [ASSUMED]

**Primary recommendation:** Measure a content-free baseline. If repeated context/tool turns are confirmed, add a short task-efficiency block to canonical `GEMINI.md` after its workspace/guide/evidence steps (`GEMINI.md:18-24`). Define output/acceptance once, retain required workspace evidence, batch independent reads only if supported, make one planned document pass, and correct failed checks. Keep quality checks and human gates unchanged. [ASSUMED recommendation; repo anchor VERIFIED: `GEMINI.md:18-24`]

No API client/cache/Batch implementation: API parameters do not imply Antigravity controls. [CITED: https://aistudio.google.com/docs/thinking; https://aistudio.google.com/docs/batch-api]

## Architectural Responsibility Map

| Capability | Primary tier | Planning implication |
|---|---|---|
| Model/effort | Antigravity session host | Use only controls shown by the confirmed host. [CITED: https://antigravity.google/docs/models] |
| Context/tool turns | AGY + `GEMINI.md` | Reuse single routing source: “`GEMINI.md` is the single routing source for AGY in this repository.” [VERIFIED: `GEMINI.md:1-3`] |
| Document layout | Exposed host document tool | Word tool/version unknown; KCS `.xlsm`/PDF Excel COM route is not a Word workflow. [CITED: task context; VERIFIED: `GEMINI.md:15`; `docs/nen-duong.md:138-157`] |
| Approval/evidence | Selected workspace / authorized human | Preserve source scope and human checkpoints. [VERIFIED: `GEMINI.md:20-24`] |

## Project Constraints (from CLAUDE.md)

- “CLI and MCP share one calculation core; do not add a second quantity engine or nest MCP servers.” [VERIFIED: `.claude/CLAUDE.md:13-14`]
- “New DWG/XLSM/PDF outputs are copies under the selected workspace/run. Never save over a source or approved deliverable.” KCS `.xlsm` uses Excel COM; `openpyxl` may inspect but not save. Approvals stay human; preserve `Decimal`/golden rounding if quantities are touched. [VERIFIED: `.claude/CLAUDE.md:15-19`]
- Root `CLAUDE.md` requires impact before editing and complete graph-change analysis before committing; this task changes no source code and authorizes no commit. [VERIFIED: `CLAUDE.md:10-11,19-22`]
- Project scope disallows cloud OCR or sending drawings externally without approval. [VERIFIED: `.planning/PROJECT.md:62-63`]

## Standard Stack and Architecture Patterns

No new package/service. Reuse the active Antigravity host and `GEMINI.md`; project directive: “Prefer the existing `pathlib`/`argparse`/operation-envelope patterns and standard library before adding dependencies.” [VERIFIED: `.claude/CLAUDE.md:49-51`]

1. **Confirm host controls:** Antigravity documents model/effort selection, with options varying by model/account. CLI lists `/model`, `/effort`, `--model`, `--effort`; IDE and CLI configs are separate. Confirm host/version first. [CITED: https://antigravity.google/docs/models; https://antigravity.google/docs/cli/reference; VERIFIED: `GEMINI.md:26-28`]
2. **Trim context; don’t hard-cap output:** longer API prompts generally increase time-to-first-token. API thinking parameters vary by model; a small `max_output_tokens` cap can truncate thinking and response. Prefer a concise response-format instruction. [CITED: https://aistudio.google.com/docs/long-context; https://aistudio.google.com/docs/thinking; https://aistudio.google.com/docs/prompting-strategies]
3. **Do not misapply cache/batch:** API caching for repeated input may improve TTFT/cost; docs do not claim it removes reasoning time or expose a host cache setting. Batch is asynchronous (target up to 24 hours), not interactive optimization. [CITED: https://aistudio.google.com/docs/optimization; https://aistudio.google.com/docs/caching; https://aistudio.google.com/docs/batch-api]
4. **Parallelize narrowly:** Antigravity documents concurrent workflows/subagents for supported App/CLI contexts—not universal parallel tool calls. Avoid new orchestration for one task without evidence; keep writes and approvals sequential. [CITED: https://antigravity.google/docs/subagents?app=cli; https://antigravity.google/docs/dynamic-workflows; ASSUMED safety recommendation]
5. **Measure:** compare wall time, model turns, tool calls/repeats, corrections, approval waits, and final acceptance on comparable tasks. If model-only latency is unavailable, report unknown; collect metadata, not personnel content. [ASSUMED]

### Code Example: Short Task Contract

```text
Goal: <one-sentence deliverable>
Scope: <selected workspace rules/evidence + relevant approved sources>
Output: <format/destination; never overwrite source>
Accept when: <objective content/layout/evidence checks>
Stop when: <missing source, unknown tool/schema, or human decision>
Run: parallelize independent reads only if supported; verify and correct failed checks.
```

[ASSUMED; retain approval and verification gates.]

## Don't Hand-Roll / Common Pitfalls

No Gemini wrapper/cache, Batch job, or timing dashboard. Existing host-log records rows as “`{idx, tool, arguments, envelope}`” and labels payload `printable_string_not_schema_stable`; it supports tool-call review, not model-latency claims. [VERIFIED: `src/kcs_core/eval.py:1820-1837`; `src/kcs_cli/main.py:1540-1549`]

- Don’t treat the estimate as a measured bottleneck. [ASSUMED]
- Don’t confuse API controls with host controls or assume IDE config applies to CLI. [CITED: docs above; VERIFIED: `GEMINI.md:26-28`]
- Token caps can truncate; repeated script loops may hit “Verification Required”; never disable review or parallelize mutable workbook/drawing writes and approvals. [CITED: https://aistudio.google.com/docs/thinking; VERIFIED: `GEMINI.md:17,58-59`; `.claude/CLAUDE.md:17-19`]

## Environment Availability

| Dependency | Status | Action |
|---|---|---|
| Antigravity host/version, plan, model/effort | Unknown; not probed | Confirm before testing. |
| Word/document tool | Unknown; not probed | Inspect live schema only in an authorized workspace. |
| Gemini API access/telemetry | Unknown; not required | No integration; model-only time may remain unknown. |

## Validation Architecture

Documentation-only: no implementation/Wave 0 test. Validate any guide change against safety gates and a comparable authorized task without relaxing acceptance. Config quote: `"nyquist_validation": true`; `"test_command": "PYTHONUTF8=1 uv run python -m pytest -q --tb=short"`. [VERIFIED: `.planning/config.json:25,54`]

## Security Domain

Config quote: `"security_enforcement": true`; `"security_asvs_level": 1`. [VERIFIED: `.planning/config.json:48-49`]

OWASP identifies ASVS 5.0.0 as latest stable; relevant chapters are V2 Validation and Business Logic, V6 Authentication, V7 Session Management, V8 Authorization, V11 Cryptography—not older numbering. [CITED: https://asvs.owasp.org/; https://github.com/OWASP/ASVS/blob/master/5.0/en/0x11-V2-Validation-and-Business-Logic.md; https://github.com/OWASP/ASVS/blob/master/5.0/en/0x15-V6-Authentication.md; https://github.com/OWASP/ASVS/blob/master/5.0/en/0x16-V7-Session-Management.md; https://github.com/OWASP/ASVS/blob/master/5.0/en/0x17-V8-Authorization.md; https://github.com/OWASP/ASVS/blob/master/5.0/en/0x20-V11-Cryptography.md]

| Category | Applies | Control |
|---|---|---|
| V2 Validation/business logic | Limited | Explicit source scope/output checks; human review. |
| V6 Authentication / V7 Session | No new code | Do not alter host auth/session. |
| V8 Authorization | Yes | Preserve workspace/tool permissions and approvals. |
| V11 Cryptography | No new code | No new keys, secrets, or crypto code. |

## Assumptions Log and Open Questions

**Assumed:** cloud time includes avoidable turn overhead; the active host exposes effort controls; concise instructions reduce rework without lowering quality. If wrong, prompt changes may not help. Actual host/model, Word tool, latency trace, and safe benchmark data are unknown.

1. Was the host IDE or CLI, and which model/effort was active?
2. Did the reported time include rendering, approvals, or user waits?
3. Can a sanitized comparable run capture timing and acceptance without personnel content?

## Sources

- Antigravity: [models](https://antigravity.google/docs/models), [CLI](https://antigravity.google/docs/cli/reference), [subagents](https://antigravity.google/docs/subagents?app=cli), [dynamic workflows](https://antigravity.google/docs/dynamic-workflows).
- Gemini API: [thinking](https://aistudio.google.com/docs/thinking), [optimization](https://aistudio.google.com/docs/optimization), [long context](https://aistudio.google.com/docs/long-context), [prompting](https://aistudio.google.com/docs/prompting-strategies), [caching](https://aistudio.google.com/docs/caching), [Batch](https://aistudio.google.com/docs/batch-api).
- OWASP: [ASVS 5.0.0](https://asvs.owasp.org/). Repository sources are cited inline.

**Confidence:** repository rules HIGH; documented host/API controls MEDIUM; cause and savings LOW. Recheck host/model docs before execution.
