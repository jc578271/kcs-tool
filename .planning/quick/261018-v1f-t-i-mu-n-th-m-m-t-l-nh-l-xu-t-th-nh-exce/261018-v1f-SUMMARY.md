---
phase: 261018-v1f
plan: 01
subsystem: autolisp
tags: [cpdg, csv, autolisp, station, aea, offline-check]
dependency-graph:
  requires: [cp-ask-lays, bc-records, bc-lay-str, bc-ent-box, bc-mid, tb-closed-p, vlax-curve-getArea]
  provides: [c:CPDGX, cpg-flat, cpg-station-m, cpg-near, cpg-dup-x, cpg-aea, cpg-fixed, cpg-intervals, cpg-to-m2, cpg-cell, cpg-csv]
  affects: [scripts/check_cpdg_boundary.py]
tech-stack:
  added: []
  patterns: [horizontal-X dong binding, actual-station AEA, registry separators, blank-not-zero cells]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - scripts/check_cpdg_boundary.py
decisions:
  - "The dong, not the outline frame center, is the station anchor; every text and outline binds by the smallest horizontal X gap."
  - "Interval volume is (A1+A2)/2 times the real station difference, computed separately for LDXKC and TC."
  - "A missing area is written as a blank cell, never a zero; duplicate dong X writes no file."
  - "CSV separators come from HKCU Control Panel International (sList, sDecimal), with comma and dot fallbacks."
metrics:
  duration: "offline implementation session"
  completed: "2026-10-18"
status: complete
host_uat: pending
plan_head_before: 9b580f0b6ef3982cae18b500a3e8289c4170740d
plan_head_after: 6b9fdc0d0597581c3e3c6f5749f232da58d571e2
commits: 2
commits_list:
  - 8e9223ca7b0f521d8367f9417385283bf5cbe42a
  - 6b9fdc0d0597581c3e3c6f5749f232da58d571e2
actuals:
  tokens: 21000
  tasks: 2
  commits: 2
---

# Quick 261018-v1f: CPDGX exports TC and LDXKC areas with stations

`c:CPDGX` writes one ASCII CSV of the CPDG outlines already on `566_CPDG_LDXKC` and `566_CPDG_TC`: one row per dong with its station text, metres, both areas, the real station difference `L`, and the two AEA volumes. The command never edits the drawing, never calls Python, and never writes xlsx or xlsm.

## What changed

| File | Change |
|------|--------|
| `autolisp/hoang_566.lsp` | Appended the pure helpers `cpg-flat`, `cpg-station-m`, `cpg-near`, `cpg-dup-x`, `cpg-aea`, `cpg-fixed`, `cpg-cell`, `cpg-intervals`, `cpg-to-m2`, `cpg-csv` plus their small recursion helpers, and the command `c:CPDGX`. `c:CPDG`, the DCL, `src/`, and the templates are untouched. |
| `scripts/check_cpdg_boundary.py` | Extended the bounded evaluator (variadic arithmetic, `strcat`, `substr`, `strlen`, `strcase`, `atoi`, `itoa`, `fix`, `1-`, `expt`, `vl-string->list`, `vl-list->string`), evaluates every real `cpg-*` defun, and asserts the read-only surface of `c:CPDGX` on that defun only. |

Command flow:

1. `cp-ask-lays` for the station-text layer, then the dong layer. A nil pick stops before any file.
2. `ssget "X"` TEXT/MTEXT on the text layer; `bc-ent-box` + `bc-mid` axis 0 gives each text X. No text names the ATTRIB-in-block cause and stops.
3. `bc-records` on the dong layer gives each dong X; `ssget "X"` XLINE/RAY on that layer stops by name; `cpg-dup-x` stops on two dongs closer than 1e-6.
4. One `bc-records` over both result layers; `tb-closed-p` plus a positive `vlax-curve-getArea` keeps an outline. REGION entities are counted and named, never summed.
5. Each text and each outline binds with `cpg-near` by horizontal X. Areas are summed per role per dong; extra outlines and missing roles become ASCII notes (`LDXKC n`, `TC n`, `no LDXKC`, `no TC`).
6. `vl-sort` orders rows by metres (ties by dong X), duplicate metres keep the smaller X, and `cpg-intervals` applies `L * (A1 + A2) / 2` per role without intermediate rounding.
7. Areas pass through `cpg-to-m2` using `INSUNITS`; headers drop `m2`/`m3` when the unit is raw.
8. `getfiled` for a `.csv`, then `sep=<sList>`, the ASCII header, and the rows through `cpg-csv`. Metres and `L` at 3 places, areas at 3, volumes at 6.

## Actual verification output

Task 1 RED (checker against the pre-CPDGX source):

```
red ok
FAIL: c:CPDGX is missing
```

Task 2 GREEN:

```
PASS: CPDG seeds each open U center on its own LDXKC or TC layers; exact layer filter, one source gather, pre-run output snapshot; wall exclusions; owned, changed, closed group required for U; source curves untouched; WCS pick/zoom conversion; CPDGX reads dóng X and closed outlines and writes a read-only CSV; station grammar, X binding, AEA intervals, units, locale separators
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run, no drawing or geometry was read, and no native BOUNDARY/UNDO result was verified
```

```
uv run ruff check scripts/check_cpdg_boundary.py          -> no findings
uv run ruff format --check scripts/check_cpdg_boundary.py -> 1 file already formatted
autolisp/hoang_566.lsp -> one UTF-8 BOM, CRLF only, 5690 lines
```

Checked helper behavior (through the real defuns, not Python copies): `Km30+087 -> 30087`, `Km30+763,93 -> 30763.93`, `Km30087 -> 30087`, `30.087`/`30`/`hello -> nil`; `cpg-near 10 (0 12) -> 12` and `5 (0 10) -> 0`; `cpg-dup-x` at 1e-6 true and 1e-4 nil; `cpg-aea 2 4 10 -> 30`; `cpg-fixed 1.225@2 -> 1.23`, `-1.225@2 -> -1.23`, `1.5@1 ',' -> 1,5`, `1000000000.1235@3 -> 1000000000.124`; `cpg-intervals` gives `L 13`, LDXKC `143`, TC nil; `cpg-to-m2` converts 4/5 and labels 6/0/other honestly; `cpg-csv` quotes only the station field and doubles an internal quote.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `1-` was missing from the bounded evaluator**
- **Found during:** Task 2 (first green run)
- **Issue:** `cpg-num` and `cpg-intlen` use `(1- i)`; the evaluator raised `KeyError: '1-'`.
- **Fix:** Added `"1-": lambda a: a - 1` next to the existing `1+`.
- **Files modified:** `scripts/check_cpdg_boundary.py`
- **Commit:** 6b9fdc0

**2. [Rule 1 - Bug] The scale-relative epsilon was too small for the 1e9 case**
- **Found during:** Task 2 (checker case `cpg-fixed 1000000000.1235 at 3 places`)
- **Issue:** The research example used `(* scale 1e-9)`; at 1e9 the float error in `(v - ip)` is about 1e-5 in scaled units, so the result was `.123` instead of `.124`.
- **Fix:** Raised the epsilon to `(* scale 1e-6)` and documented why.
- **Files modified:** `autolisp/hoang_566.lsp`
- **Commit:** 6b9fdc0

### Checker literal adapted to the actual wiring

The plan asked for `vl-sort` before `cpg-aea` **inside** the raw `c:CPDGX` body. The AEA formula lives in `cpg-intervals`, which the command calls, so the checker asserts `vl-sort` before `cpg-intervals` in that body and separately asserts `cpg-aea` is defined and evaluated. This is the same ordering guarantee the plan wanted, without duplicating the formula in the command. All other listed literals are asserted verbatim.

## Known Stubs

None. The command reads live drawing entities and writes the user-chosen CSV. No placeholder data, no hardcoded cells.

## Threat Flags

None beyond the plan's register. The command adds no network, auth, or schema surface; it reads the open drawing and writes one local CSV chosen by the user.

## Deferred / Pending

- **Host APPLOAD and command run is pending (human check).** Do not claim it passed. On a disposable copy: APPLOAD `autolisp/hoang_566.lsp` (load must stay quiet), run `CPDGX`, pick the station-text layer and the dong layer, then open the CSV in Excel. Confirm one row per dong, a hand-checked `L*(A1+A2)/2`, numeric cells, and the drawing unchanged. Never save the source DWG.
- Two implementations of the AEA formula now exist (AutoLISP doubles here, `Decimal` in `src/kcs_core/calc.py`). Compare at the displayed cell, not by string equality.

## Self-Check: PASSED

- `autolisp/hoang_566.lsp` — FOUND
- `scripts/check_cpdg_boundary.py` — FOUND
- `8e9223ca7b0f521d8367f9417385283bf5cbe42a` — FOUND (ancestor of HEAD)
- `6b9fdc0d0597581c3e3c6f5749f232da58d571e2` — FOUND (HEAD)
