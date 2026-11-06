---
phase: quick-261106-nfo
plan: "01"
subsystem: documentation
tags: [AGY, workspace, TimeMark, culvert, K95, K98, pytest]

requires: []
provides:
  - Detailed Vietnamese shared playbooks for TimeMark, round culverts, box culverts/HCDS, and K95/K98 earthwork.
  - AGY routing guidance for workspace paths, missing MCP tools, evidence, and human approval boundaries.
affects: [GEMINI.md, shared domain guides, workspace docs test]

actuals:
  tokens: 25863
  tasks: 2
  commits: 0
plan_head_before: 2a428898450beb125d71b855dd95bc7fc2b75d1c
plan_head_after: 2a428898450beb125d71b855dd95bc7fc2b75d1c

tech-stack:
  added: []
  patterns:
    - "Parse CLI examples through argparse without dispatching commands."
    - "AST-check direct MCP examples against public server tool signatures without importing the server."

key-files:
  created:
    - .planning/quick/261106-nfo-expand-shared-workspace-playbooks-and-ag/261106-nfo-SUMMARY.md
  modified:
    - GEMINI.md
    - docs/cham-chuyen.md
    - docs/cong-tron.md
    - docs/cong-hop-hcds.md
    - docs/nen-duong.md
    - tests/test_workspaces.py

key-decisions:
  - "Keep GEMINI.md the single AGY routing source; external Excel/AutoCAD schemas must be checked live rather than assumed."
  - "Distinguish workspace-relative input paths, run-relative custom outputs, and explicit MCP run paths."
  - "Keep PDF AEA and tabular AEA as distinct handoffs; areas.json is not implicitly ingested by volume."

patterns-established:
  - "Human evidence, job-specific scope/rates/schedules, and approval identities remain workspace-local."
  - "CLI/MCP syntax tests validate examples only; they do not execute KCS workflows or certify AGY acceptance."

requirements-completed: [quick-261106-nfo]
coverage:
  - id: D1
    description: "Expanded AGY routing and four workspace-agnostic operational playbooks."
    requirement: quick-261106-nfo
    verification:
      - kind: unit
        ref: "tests/test_workspaces.py::test_shared_guides_are_workspace_agnostic"
        status: pass
    human_judgment: true
    rationale: "The offline contract test cannot establish that AGY has read or executed the guides, nor replace engineering/source review."
  - id: D2
    description: "CLI and public KCS MCP examples are syntactically checked without dispatch or server startup."
    requirement: quick-261106-nfo
    verification:
      - kind: unit
        ref: "tests/test_workspaces.py::test_shared_guides_are_workspace_agnostic"
        status: pass
      - kind: other
        ref: "git diff --check"
        status: pass
    human_judgment: false

metrics:
  duration: "not measured"
  completed: 2026-11-06
status: incomplete
---

# Quick 261106-nfo: Shared workspace playbooks summary

**Expanded AGY routing and four Vietnamese playbooks with conditional construction profiles, material-quantity formulas, historical calculation pitfalls, and offline CLI/MCP contract checks.**

## Performance

- **Duration:** Not measured; executor start timestamp was not captured.
- **Completed:** 2026-11-06T10:40:47Z
- **Tasks:** 2/2
- **Files modified:** 6 task files; this summary is an additional planning artifact.

## Accomplishments

- Expanded `GEMINI.md` with workspace selection, guide routing, missing-server/tool escalation, AGY CLI-vs-IDE configuration distinction, verified catalog usage, script/Verification Required boundaries, and input/output path rules.
- Expanded the four domain guides with operational sequences and restored the requested technical corpus: construction/component profiles, unit-bearing quantity formulas and conditional reference tables, workbook/report patterns, and specific historical mistakes with verification steps. Shared reference values are explicitly conditional; workspace/job evidence must confirm applicability before use.
- Extended the existing shared-guide test to parse 36 one-line KCS CLI examples using `shlex` and `build_parser().parse_args()` only, AST-check 32 direct KCS MCP calls against `@mcp.tool` signatures without importing/running `server.py`, and assert that the HCDS guide retains concrete, steel, joint formulas, conditional reference values, and diagnostic cases.

## Task Commits

No commits were created, as directed by the orchestrator; the parent will make the single scoped documentation/test integration commit. HEAD remained `2a428898450beb125d71b855dd95bc7fc2b75d1c` (measured plan commit count: 0).

## Files Created/Modified

- `GEMINI.md` — canonical AGY routing and safety boundaries.
- `docs/cham-chuyen.md` — OCR/plate/dedup failure patterns; accepted-trip duration formulas, Excel-time rules, and reusable report formulas/layouts.
- `docs/cong-tron.md` — conditional precast-pipe construction profile; annulus formula and eight reference areas; ordered conditional coefficient branches; procurement adjustments kept separate from design quantities; historical quantity pitfalls.
- `docs/cong-hop-hcds.md` — three conditional material branches: concrete component/pour and segment accounting; reinforcement length/mass with conditional weight and procurement references; body-body/body-wing joint counts and seven material buckets. Includes symbolic helper formulas, subtotal/range/cache pitfalls observed in one box-culvert workbook, and a separate applicability gate for HCDS.
- `docs/nen-duong.md` — closed polygons/holes, AEA and bounded interpolation, remaining quantity, K95/K98 job-profile rules, and specific geometry/rounding/provenance failure cases.
- `tests/test_workspaces.py` — parser-only CLI and AST-only MCP example contract checks added to the existing test.
- `.planning/quick/261106-nfo-expand-shared-workspace-playbooks-and-ag/261106-nfo-SUMMARY.md` — this execution record.
- `workspaces/4. tra_linh/CH_HCDS_Km115-123/docs/doi-soat-cong-thuc.md` — parent-created, workspace-local read-only workbook diagnostic evidence (exact source addresses/formulas and seven one-joint E/H coefficients; source-specific, unverified, not universal). SHA-256 of the inspected workbook: `53c07d0cb886aa485b8c94b841419fc159aba5e81d5d35d417dc4c42f32f2109`. The note is local/ignored and was not edited or staged.

## Decisions Made

- Kept `GEMINI.md` as the only routing table. External Excel/AutoCAD capability names and signatures are not asserted unless the live host exposes them.
- Relative input paths remain workspace-relative; explicit run IDs/paths identify a run, while custom outputs are run-relative and contained.
- Preserved technical reference tables only as conditional profiles: verify drawing, construction type, material/grade, foundation, scope, and rule identity in the current workspace before applying any coefficient. The reviewed box-culvert workbook does not establish the same construction/material profile for HCDS.
- Kept distinct design quantity, procurement adjustment, material consumption, and contract valuation; missing/excluded/hidden/unconfirmed quantities are not zero. Do not compare concrete and FS totals as equal-scope totals unless component coverage is reconciled (one observed workbook's FS included apron and left/right wings while its concrete sheet covered body only).
- `areas.json` is not described as an automatic input to tabular `volume`; the PDF AEA operation is documented as its separate confirmed-section handoff.
- The CAD `discover` proposal does not itself create the complete summary JSON required by `confirm`. The guide requires a supported, independently checked handoff and tells the operator to stop rather than inventing a converter/script. The generic `confirm` token is not presented as a named human identity or external sign-off evidence.

## Deviations from Plan

None. No production code, source datasets, archived history, README, `.claude/README`, STATE, ROADMAP, host configuration, or dependency files were changed. No task or metadata commit was made per the parent integration instruction.

## Issues Encountered

- The first test run caught an over-escaped regex in the new CLI-example matcher; it was corrected. The technical assertions also needed wording aligned to the guide's actual Vietnamese headings; those assertions now target the content present, and the focused tests pass.
- The documented CAD proposal-to-confirm handoff is not fabricated: `discover` writes `sections.json`, while `confirm` requires a complete summary input. The guide explicitly stops if no supported summary handoff is available.
- The parent inspected the reference XLSX as raw OOXML, read-only, and recorded exact formula/address evidence in the workspace-local note. The shared guide documents conditional patterns and observed defects without active job paths or adopting the workbook as an approved template. It distinguishes the concrete-sheet body scope from the FS scope that also includes apron/left-right wings; do not compare them as like-for-like totals.

## Verification

- `PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -X utf8 -m pytest -q -p no:cacheprovider tests/test_workspaces.py::test_shared_guides_are_workspace_agnostic tests/test_workspaces.py::test_help_and_parse_station_need_no_workspace` — **2 passed**.
- `git diff --check` — **passed**.
- **36** one-line CLI examples parsed; no command `main` or `args.func` was invoked.
- **32** MCP example calls parsed and matched against current public tool signatures; no MCP server/host was started.
- The user-authorized reference workbook was inspected read-only by the parent; exact formula/address/cache observations are preserved in the parent-created workspace-local note listed above. This executor did not open or recalculate the workbook, start Excel/COM, save any workbook, or access PDF/DWG/image/AutoCAD/AGY hosts. Selected inspected formula caches were empty; this is not a claim about every workbook cell. Syntax validation is not AGY acceptance or engineering sign-off.
- Technical references retain source units, symbolic variables, formula scope/assumptions, rounding stage where applicable, and provenance/approval constraints. The box-culvert formulas are limited to rectangular, uniform, perpendicular-end prismatic bodies; non-uniform, skewed, or haunched geometry needs separately approved source geometry. The earthwork AEA uses actual station intervals and interpolation is bounded by confirmed stations.
- No known implementation stubs were introduced; angle-bracket command values are explicitly symbolic job inputs.

## Deferred / Human Acceptance

AGY read/execution trace and host acceptance remain unverified by scope. Before applying these guides to a real job, an authorized engineer must confirm the workspace-local source, units, scope, schedule/rate rules, output template, and approvals. Do not treat the offline test as acceptance.

The revised technical content awaits explicit human approval; this summary stays `status: incomplete` and the parent must not treat the quick task as finally accepted. Review the technical portions specifically: `docs/cong-tron.md` sections “Cấu tạo tham chiếu”, “Công thức và bảng hệ số tham khảo”, and “Lỗi kỹ thuật”; `docs/cong-hop-hcds.md` sections “Cấu tạo và phạm vi vật liệu”, “Công thức hình học”, the new “Bê tông”, “Thép”, “Mối nối” sections, and “Lỗi công thức và đối soát vật liệu”; `docs/cham-chuyen.md` sections “Lỗi OCR/đối soát” and “Công thức và bố cục báo cáo”; and `docs/nen-duong.md` section “Công thức/điều kiện kỹ thuật và các lỗi nền đường đã gặp”. The workbook-specific exact addresses and formula observations remain in the parent-created workspace-local note, not in shared routing/docs. Check the historical technical content and that conditional profiles/formulas are not mistaken for universal approvals.

## Self-Check: PASSED

All six scoped task files and this summary exist; the two targeted tests and `git diff --check` pass. The parent-created local diagnostic note is listed as evidence but was not edited. No task commits were made, as instructed; HEAD remains unchanged. Human review of the revised technical content remains pending, so status stays incomplete.
