---
phase: quick-261116-gu0
plan: 261116-gu0
subsystem: documentation
tags: [AGY, OCR, image-proposals, culverts, auditability]
requires: []
provides:
  - Canonical AGY guidance for explicit-page cached-OCR navigation, source-image review, and unapproved vision proposals.
  - Cống tròn guide documenting the bounded packet/proposal workflow, schema boundaries, and live MCP stop conditions.
affects: [GEMINI.md, docs/cong-tron.md, AGY KCS workflow]
tech-stack:
  added: []
  patterns: [OCR is navigation-only; cloud image review requires explicit page selection and live KCS MCP verification]
key-files:
  created: [.planning/quick/261116-gu0-fix-agy-cloud-vision-takeoff-ocr-source-/261116-gu0-SUMMARY.md]
  modified: [GEMINI.md, docs/cong-tron.md]
key-decisions:
  - "Keep GEMINI.md as the canonical AGY routing source; use docs/cong-tron.md for detailed culvert procedures."
  - "Do not treat the currently broken CLI launcher or developer-only isolated CLI bootstrap as an AGY fallback or acceptance."
  - "A selected-page packet and OCR cache coverage do not establish full-document takeoff coverage."
requirements-completed: []
duration: unknown (bounded continuation; start time not recorded)
completed: 2026-11-16
status: incomplete
---

# Quick 261116-gu0: OCR source location and AGY image interpretation Summary

**AGY guidance now routes expressly authorized scan-PDF work through cached OCR navigation, selected source images, and a proposal-only DRAFT; live AGY acceptance remains blocked by the unavailable KCS MCP and broken installed CLI launcher.**

## Progress

- Plan tasks 1–2 (implementation and focused verification) were completed by the main executor before this documentation continuation.
- The documentation portion of Task 3 is complete. Task 3 and the overall plan remain incomplete: a native AGY image-read tool call was observed, but its turn timed out before returning any structured proposal. No live AGY-to-KCS submission or full-document takeoff has been accepted.
- No source/test/config/STATE changes, stage/unstage operations, or commits were made in this continuation, per the bounded task instructions.

## Documentation delivered

- `GEMINI.md` keeps canonical AGY routing, explains the explicit-page image workflow and proposal contract, and states that CLI examples are not a fallback when MCP is absent.
- `docs/cong-tron.md` replaces the blanket scan-only refusal with a narrowly authorized image workflow while preserving catalog limits, workspace confinement, read-only sources, human approvals, and no-script/no-nested-MCP boundaries. It documents the packet, proposal fields, unresolved-value behavior, DRAFT workbook, and MCP checks.

## Verification and implementation results reported by the main executor

- Focused suite: 73 tests passed in 5.06 seconds.
- Full offline suite: 679 passed, 9 deselected, 10 existing warnings in 57.61 seconds.
- Ruff passed for changed source and new tests. `tests/test_kcs_mcp.py` has a pre-existing E741 ambiguous `l` warning at line 1136 (line 1134 in the user's staged version); it was not introduced or fixed here.
- Selected-source developer entry test used an isolated trusted-source bootstrap (not an AGY fallback) to prepare `workspaces/4. tra_linh/cong_tron/scratch/vision-261116-gu0/packet.json` for pages 11, 13, and 43. It verified source SHA-256 `32fbe3879be12aeeb75dc9420b5a72d446cef8b4f0e61b28d56f40c80aab597f`, reused 233/233 cached OCR pages without initializing the OCR runtime, and produced packet SHA-256 `2182a9660936ac4c8200f1e1932b85a722c066e9516f37814914c989545e6429`. Three selected page images are not proof of full-document coverage.
- Actual AGY native image-read smoke: `scratch/vision-261116-gu0/agy-image-smoke.ndjson` records conversation `5ba3a556-c55d-46db-a137-d56804b6de27`, native `read_file` calls for packet/schema and `p0011.png` all reaching DONE (image step 4). The turn then hit its 150-second print timeout (`DEADLINE_EXCEEDED`, exit 3), with an empty response and no structured extraction proposal. This proves a native image-read call ran, NOT correct extraction or E2E acceptance. No retry/model/permission override or MCP/config change was made.
- AGY's configured KCS MCP command points to nonexistent `D:/cty566/kcs-tool`; the server/tools were absent from the live roster. The installed `.venv/Scripts/kcs.exe pipe --help` fails with `uv trampoline failed to canonicalize script path`. Isolated installed-module discovery returns None for both `kcs_mcp` and `kcs_cli`; merely changing the Python executable path is not proof the adapters can load. The source checkout's CLI entry and local MCP schemas were verified through developer tests, not claimed as a live AGY fallback.
- `git diff --check` passed. The staged-content fingerprint remained `5255efd0c5d5c500c690a5751f0cc133b43ca8d4eeb26f9f089c4bbe5596ffee`.

## Blocked follow-up

The operator must inspect `/mcp` in the AGY CLI, correct its KCS command to this existing checkout, reload the host, and verify that `pipe_vision_prepare` and `pipe_vision_draft` are exposed with their live signatures. Only then can the integrated AGY workflow prepare images and submit proposals through live KCS tools. A native image-only read was observed separately, but its timed-out turn produced no proposal. Do not substitute the installed CLI launcher, isolated developer bootstrap, scripts, or OCR output for that missing live MCP path. A separate image read is not full-document takeoff acceptance; explicit source/page coverage and human engineering review remain necessary.

## Deviations from Plan

The oversized initial planning agent was stopped after exceeding seven minutes without producing a plan; the orchestrator wrote the bounded plan and implemented/verified tasks 1–2. The documentation executor completed its scoped changes without touching source/tests/config or STATE. The orchestrator subsequently recorded the image-read timeout and updates STATE. The plan remains incomplete because the live MCP prerequisite is unavailable and no completed image-interpretation proposal was returned.

## Self-Check: PASSED

All three deliverables exist. `git diff --check -- GEMINI.md docs/cong-tron.md` passed, and the staged-content fingerprint remained `5255efd0c5d5c500c690a5751f0cc133b43ca8d4eeb26f9f089c4bbe5596ffee`. No commit hashes exist because commits were explicitly prohibited.
