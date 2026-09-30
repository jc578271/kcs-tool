---
phase: 260930-qe1
plan: 01
subsystem: docs
tags: [culvert, agy-routing, documentation]
status: complete
requires: []
provides:
  - "docs/cong-tron.md — locked Chi_Tiet_Cong culvert makeup and branch order"
  - "GEMINI.md first-choice row that opens the guide before a culvert takeoff"
affects:
  - GEMINI.md
tech-stack:
  added: []
  patterns: []
key-files:
  created:
    - docs/cong-tron.md
  modified:
    - GEMINI.md
decisions:
  - "Guide records measured-vs-inferred culvert inputs and the locked sheet branches; it is not a calculator and does not replace pipe --volume or pipe_catalog"
  - "GEMINI.md gained exactly one row directly above the unchanged catalog row"
metrics:
  duration: 8
  completed: 2026-09-30
actuals:
  tokens: 3152
  tasks: 1
  commits: 1
plan_head_before: 38a63757b7a92a2bbfa06fbdf7a13795d68b6b8c
---

# Phase 260930-qe1 Plan 01: Culvert makeup guide for agy Summary

Vietnamese culvert makeup guide (`docs/cong-tron.md`) with the locked `Chi_Tiet_Cong` rates and `IF` branch order, plus one GEMINI.md first-choice row that routes agy to it before any culvert takeoff.

One task, executed as written apart from one documented deviation below.

## What Was Built

- `docs/cong-tron.md` — UTF-8, no BOM, LF, one trailing newline. Copy of the locked plan body: scope (EC03, 31 culvert rows, rows 6–36, sheet title still says 28), the measured-only inputs (lý trình, tuyến, số cửa, D, t, L, số đốt, K1/K2), the derived items (`floor(L) × số cửa`, `IF(L>=50, -n, 0)`, `IF(N2>=20,-2,IF(N2>=8,-1,0))`, the K2 column title `K2>=10` being wrong), the annulus `V = (π/4) × ((D+2t)² − D²) × L_đốt` with the eight m²/m section rates, the four at-site rates (Móng C16 / Đầu+cánh+sân C16 / Lót C10 / Đá dăm) in sheet branch order, bitum `π × (D+2t) × L × n` with the head/sân adders, and the two notes (nhựa đặc 1,25 kg/m², 1 phuy = 200 kg; gối đúc sẵn 0,180/0,280/0,400/0,650 m³).
- `GEMINI.md` — one new first-choice row (`| Bóc khối lượng cống tròn | …`) inserted as the first data row, directly above the untouched `| Cống tròn: danh mục …` catalog row.

## Verification

Plan's automated check ran and passed (`VERIFY OK`): all 37 rate/formula tokens present in sheet order, the header/`6–36`/`28`/`233`/`pipe --volume`/`pipe --scan` assertions, exactly one GEMINI.md line naming `docs/cong-tron.md`, that line above an unchanged catalog row still carrying `pipe_catalog` and `không phải m³`, and `git diff --name-only -- src templates pyproject.toml` empty.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Plan body order contradicted the plan's own verify needle order**
- **Found during:** Task 1 verify (first run)
- **Issue:** The verify walks its needles forward with `pos = i + len(n)`, placing `1,25` and `200 kg` AFTER `0,650`. The plan body puts the "Nhựa đặc … 1,25 kg/m² bitum … 200 kg" note BEFORE the "Suất thể tích một gối … D2000 → 0,650" note, so the needle `1,25` had no occurrence left after `0,650`. Reproduced against the plan file's own body text (extracted lines 69–132): identical `FAIL 1,25`.
- **Fix:** Swapped the order of those two notes in `docs/cong-tron.md` only. Both paragraphs are verbatim; no digit, rate, or `IF` branch order changed, and the verify was not weakened (it is byte-for-byte the plan's command). The orchestrator constraint for this task was to fix only the new guide until the verify passes.
- **Files modified:** `docs/cong-tron.md`
- **Commit:** 492ae48

No other deviations. Nothing was installed, no workbook or PDF was opened, no `kcs` command was run.

## Commits

- `492ae48` — `docs(quick-260930-qe1): culvert makeup guide for agy` (`docs/cong-tron.md`, `GEMINI.md` only)

## Not Committed (per task constraints)

- This SUMMARY.md, `260930-qe1-PLAN.md`, STATE.md, ROADMAP.md — not committed, not updated.
- Pre-existing dirty files left untouched: `.gsd/dispatch-isolation-sentinel.json` (M), `scratch/hoang_566.dcl` and `scratch/hoang_566.lsp` (D), `autolisp/` (untracked).

## Self-Check

- `docs/cong-tron.md` exists — FOUND
- `GEMINI.md` new row present with unchanged catalog row beneath — FOUND
- Commit `492ae48` exists and contains only those two files — FOUND

## Self-Check: PASSED
