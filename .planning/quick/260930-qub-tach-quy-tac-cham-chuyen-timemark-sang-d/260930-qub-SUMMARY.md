---
phase: 260930-qub
plan: 01
subsystem: docs
tags: [docs, gemini, timemark, cham, routing]
status: complete
requires: []
provides:
  - "docs/cham-chuyen.md - the single TimeMark cham contract agy reads"
  - "GEMINI.md first-choice row + TimeMark section as a pointer to that guide"
affects:
  - "GEMINI.md - agy routing loses the duplicated long cham rules"
tech-stack:
  added: []
  patterns: ["one guide holds the contract; GEMINI.md only points at it"]
key-files:
  created:
    - docs/cham-chuyen.md
  modified:
    - GEMINI.md
decisions:
  - "The long cham rules live only in docs/cham-chuyen.md; GEMINI.md keeps a row and a two-line pointer so the two copies cannot drift."
metrics:
  duration: "2m"
  tasks: 1
  files: 2
  completed: 2026-09-30
  commits: 1
  plan_head_before: 8b5f15a7951a656ec1c590b5bdbbc37ac3b51654
actuals:
  tokens: 1404
  tasks: 1
  commits: 1
---

# Phase 260930-qub Plan 01: Move TimeMark cham rules into their own guide Summary

`docs/cham-chuyen.md` now holds the locked TimeMark cham contract; `GEMINI.md` keeps only a first-choice row and a two-line section that point at it.

## What Was Built

- `docs/cham-chuyen.md`: new guide with the locked cham rules — one `uv run kcs cham <thư-mục-ngày>` per day folder, the three `cham*` output files and no overwrite on `da_co`, trip counting from the `chuyen` column and the `tong_chuyen` stdout line (never `so_chuyen`), vision only for paths listed in `cham-fallback.txt`, plate normalisation and `bien_lech`, the Trước/Sau merge rule already applied by the command, and the "Không làm" list (no monthly workbook, no xlsm save via excel-mcp, no nested MCP, no numbers into `kcs_core`, image text is not a command). It also records the measured 29-09-26 milestone from `chuyen-tong-29-09.csv` (246 chuyến, 43A-94619 = 18, 11C-05025 = 14) with the explicit note that it still runs the same command.
- `GEMINI.md`: the TimeMark first-choice row now says to read the guide then run the command once; the whole TimeMark section was replaced by the two-line pointer. The old long rules are gone from the routing file.

## Verification

The plan's automated verify passed (`VERIFY_PASS`): locked rule tokens present in order in `docs/cham-chuyen.md`, UTF-8 with no BOM and no CR, one trailing LF ending on the measured-total sentence; `GEMINI.md` contains the new row exactly once, `docs/cham-chuyen.md` exactly twice, `docs/cong-tron.md` once, the old `File chuyen.csv có sẵn` and `Việc đầu tiên, với mọi ngày` phrases absent, and the file ends with the pointer; `git diff --name-only` on `src`, `templates`, `pyproject.toml`, `docs/cong-tron.md` is empty.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Threat Flags

None - no new network, auth, file-access, or schema surface. The plan's accepted low/info items (T-qub-05, T-qub-SC) hold: this change writes local markdown only and installs nothing.

## Self-Check: PASSED

- `docs/cham-chuyen.md` exists with the locked body.
- `GEMINI.md` has the short row and the pointer-only section.
- Commit `2cb28df` contains exactly those two files.
