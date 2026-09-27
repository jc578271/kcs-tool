---
phase: 260927-cy4
plan: 01
subsystem: cad-autolisp
tags: [autolisp, autocad, bocat, boundary, cross-section, batch]

# Dependency graph
requires:
  - phase: 260926-m8f
    provides: "scratch/hoang_566.lsp with c:TRIMBUN, c:K98BIEN, c:HTCU and the local error-handler shape"
provides:
  - "c:BOCAT appended to scratch/hoang_566.lsp"
  - "bc-in, an inclusive XY-in-box test that ignores Z"
  - "bc-count, an entnext walk that counts entities newer than a remembered entlast"
affects: [batch-boundary-command, future lisp commands in hoang_566.lsp]

actuals:
  tokens: 1250
  tasks: 1
  commits: 1

status: complete
---

# Phase 260927-cy4 Plan 01: Batched BOUNDARY across cross-sections Summary

`c:BOCAT` appended to `scratch/hoang_566.lsp`: window the sections (or Enter for the whole
drawing), learn the section step from two interior picks, then run `_.-BOUNDARY` once per
stepped station in one undo group, skipping any station that creates nothing and never
writing the drawing to disk.

## What Was Built

| Item | Detail |
|------|--------|
| `scratch/hoang_566.lsp` | +137 lines appended after the existing 50114 bytes; prefix byte-identical (sha256 `cca4b5f6…b4a6787`), BOM kept, no CR bytes |
| `bc-in` | `(pt box)`: true when X and Y sit inside the low/high XY box inclusive; Z is ignored |
| `bc-count` | `(ent)`: walks `entnext` from the remembered entity (`nil` walks from the first entity) and returns the count of newer entities |
| `c:BOCAT` | `getpoint` first corner or Enter → `getcorner` → two interior picks → step → box → walk → one `_.-BOUNDARY` per station → one undo group → counts |

Prompt order, as planned: `Góc thứ nhất, hoặc Enter để lấy cả bản vẽ` → `Góc còn lại`
(only when a corner was picked) → `Điểm trong mặt cắt đầu` → `Điểm cùng vị trí ở mặt cắt kế
tiếp` (rubber-banded from the first interior point).

## Key Decisions

- **Step = two interior points, not a typed distance.** One point has no direction and a
  third pick for direction would be more lisp, not less. The walk only moves in the one
  direction the two picks define; it never walks backward.
- **Box from the picked window, or from `EXTMIN`/`EXTMAX` plus the first interior point.**
  Enter for the whole drawing sorts stale extents against the start point so the first
  station always counts as inside.
- **The walk stops on the box edge or 2000 stations, never on a miss.** A station that
  creates no entity increments the miss count and the walk continues; nothing is deleted.
- **Undo opens only after the walk list is non-empty.** The two stop cases (identical
  points, first point outside the box) print and return without ever opening a group.
- **`_.-BOUNDARY` with just the point and an empty string.** No advanced options, no island
  or object-type override, so the result matches a manual command-line boundary. No dialog
  form is called.
- **Layer and color untouched.** The new code never reads or assigns `CLAYER` / `CECOLOR`;
  new entities land on the current layer and color because the boundary command does that,
  not this code. Only `OSMODE` and `CMDECHO` are set and both are restored.
- **No entity is built or deleted by this code.** The boundary command is the only geometry
  creator; `bc-count` only reads the entity list.
- **`CMDACTIVE` follow-up.** A station that leaves the command open gets one more empty
  string through the same caught call; still active → the walk stops and the reason is
  reported. No cancel character is ever sent.

## Verification

Plan automated check run from the repo root — prints `ok`:

```
uv run python -c "…prefix sha256, balance, required strings, getvar/setvar allow-lists,
                    comment/string paren rules, no-T-binding, rejected-token list…"
```

Specifically confirmed:

- prefix sha256 `cca4b5f665b41f7054cc6eecf053abc08741b4c10f91d769f2b30a835b4a6787` unchanged,
  file starts with the UTF-8 BOM, no `\r` byte anywhere, 55099 bytes total
- whole-file paren balance 2337 + 215 = 2552 each way; no paren in any appended comment or
  string; balanced `cond` with the single restore after it
- all 15 required Vietnamese strings present; `2000`, `1e-6`, `EXTMIN`, `EXTMAX`,
  `getcorner`, `getpoint` present
- `setvar` names exactly {OSMODE, CMDECHO}; `getvar` names exactly
  {OSMODE, CMDECHO, CMDACTIVE, EXTMIN, EXTMAX}
- no rejected token: `entdel`, `entmake`, `ssget`, `zoom`, `vla-*`, `vlax-`, `_.open`,
  `_.save*`, `getkword`, `dwgname`, `clayer`, `cecolor`, no existing command name, no
  existing `defun tb-` / `kb-` / `hc-` redefinition
- no defun parameter or local, `lambda`, `foreach`, or `setq` target named `T`
- tracer feedback gate: verify re-run end-to-end after the append — passes; expanding was
  not required (single-task plan)

The lisp was **not** APPLOADed and no drawing was opened, saved, or plotted. No CAD, Civil 3D
or Excel host was called, and no MCP tool was used.

## Deviations from Plan

None - plan executed exactly as written.

## Notes and Context

- The commit `c68e0ad` touches only `scratch/hoang_566.lsp`, so it also carries the
  **pre-existing uncommitted HTCU rework** that was already in the working tree when this
  task started (235 insertions / 266 deletions vs `HEAD`). The plan sanctioned that
  explicitly: "the bytes before the append stay identical, including the uncommitted lid
  behavior already in the working tree". The prefix hash proves the body this task was
  handed was not modified by it.
- The working tree is self-consistent: `hc-loops`, `hc-walk`, `hc-mean-y`, `hc-span`,
  `hc-top`, `hc-steep-p`, `hc-lid`, `hc-dedup`, `hc-take`, `hc-codes` all exist, so
  `c:HTCU` resolves every helper it calls.
- `.gsd/dispatch-isolation-sentinel.json` stays modified and unstaged, per the task
  constraints. `PLAN.md` and this `SUMMARY.md` are not committed — the orchestrator owns
  the docs commit.
- Behaviour still unproven against a live drawing: the two-pick step relies on the engineer
  picking the *same relative* point in two adjacent sections. That is a human-input
  assumption, not something this check can evidence. The command also assumes `EXTMIN` /
  `EXTMAX` are set for the Enter path, matching the plan's "stale extents" wording.

## Self-Check: PASSED

- FOUND: `scratch/hoang_566.lsp` (55099 bytes, +137 lines, prefix sha256 unchanged)
- FOUND: commit `c68e0ad` — `files: scratch/hoang_566.lsp` only
- FOUND: `.planning/quick/260927-cy4-th-m-command-bo-boundary-h-ng-lo-t-m-t-c/260927-cy4-SUMMARY.md`
