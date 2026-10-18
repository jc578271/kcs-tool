---
phase: 261018-ft2
plan: 01
type: summary
status: complete
subsystem: autolisp
tags: [cpdg, autolisp, u-curve, selection]
files_modified:
  - autolisp/hoang_566.lsp
requirements: []
decisions:
  - "cp-u-pt returns cp-cen of the native bc-ent-box record only when all four coordinates are numeric and both spans exceed 1e-6"
  - "cp-ask-pts keeps the same name and the same single caller in c:CPDG; only the nil message changed"
metrics:
  tasks: 1
  files: 1
  lines_added: 47
  lines_removed: 8
---

# Quick task 261018-ft2: pick U polylines for CPDG

Implementation complete. **Uncommitted; awaiting manual user test.** No CAD host was run, no drawing was opened, nothing was staged or committed.

## What changed

Only the appended CPDG portion of `autolisp/hoang_566.lsp` changed. The protected prefix (first 119121 bytes after the BOM) and the trim block (`cp-circle-nearest` through just before `cp-in-grp`) are byte-identical to HEAD.

- Added `cp-u-pt` immediately before `cp-ask-pts`. It validates all four bounding-box coordinates with `numberp` before any subtraction, applies a `listp` guard, requires both absolute spans to exceed `1e-6`, and then returns `cp-cen` of the record (XY midpoint, Z 0). Flat, thin, nil, short, or malformed records return nil.
- Replaced the `getpoint` loop in `cp-ask-pts` with repeated `tb-pick` of a single U curve. It accepts only an open `LWPOLYLINE`/`POLYLINE`; a block, any other type, a closed curve, a failed `bc-ent-box`, or a degenerate box prints a Vietnamese message and continues rather than aborting. `cp-has-en` skips a repeated ename. Picks are kept in pick order and Enter ends the selection. No entity is modified.
- Changed the only nil-message sentence in `c:CPDG` from `Chưa chọn điểm trong. CPDG dừng.` to `Chưa chọn nét chữ U. CPDG dừng.`
- Added three permanent `cp-u-pt` assertions inside the existing `and` of `cp-fix-demo`: normal box center, flat box nil, thin box nil.

Diff: 47 insertions, 8 deletions (55 changed lines), within the 60-line budget. No new abstractions beyond the single helper.

## Verification actually executed

All host-free, from `D:/cty566/kcs-tool`:

- Encoding/bytes: single UTF-8 BOM, every newline is CRLF (no bare LF), checked after write.
- Prefix SHA256 `65f18424...a146dde` matches the required hash and the same byte range of HEAD after CRLF normalization.
- Trim block SHA256 `1be9f701...b20b0fa` matches, and the trim text equals HEAD.
- All 13 locked functions (`cp-cen`, `cp-in-grp`, `cp-free-pt`, `cp-bo-set`, `cp-bo-seeds`, `cp-bo-try`, `cp-bo-one`, `cp-ray-at`, `cp-pocket`, `cp-shift`, `cp-cut-grounds`, `cp-grp-at`, `cp-zoom-back`) equal HEAD when each is extracted through its own balanced closing parenthesis. The plan's next-defun extractor was intentionally not used because the new comment would falsely mark `cp-zoom-back` as changed.
- `c:CPDG` equals HEAD with exactly the one nil-message replacement; the old sentence is absent.
- `cp-ask-pts` contains no `getpoint`, no `ssget`, no `entmod`/`entdel`; the appended portion has exactly one `getpoint`, the window prompt.
- Balanced-parenthesis scan performed structurally (strings and `;` comments ignored), not by raw count; no comment or string in the appended code contains parentheses; no `t` parameter or local; no `(last` call.
- Forbidden operation tokens (save/open/entdel/tb trim helpers/other defun prefixes) absent from appended code.
- `cp-u-pt` parsed and evaluated with a host-free evaluator against the real `cp-cen` definition:
  - accepted: normal (0,0,4,3) -> (2.0,1.5,0.0), negative, translated, integer coordinates
  - rejected with nil: zero width, zero height, zero both, span 1e-7, nil box, short box, non-numeric coordinate
- The three permanent demo forms in `cp-fix-demo` were parsed and evaluated true.
- Fake-host simulation of `cp-ask-pts`: picks U1, block, line, closed, box failure, flat box, duplicate U1, U2, Enter -> returns the two centers in pick order, prints the five rejection/dedup messages, never aborts; all-invalid run returns nil on Enter.
- `git diff --check` passed.
- Final orchestrator pass checked IF and user-function call arities, confirmed all three new assertions are inside the existing `and`, and executed the complete `cp-inside-demo`, `cp-source-demo`, and `cp-fix-demo`. A misplaced closing parenthesis in the added assertion block was corrected before this successful run. Native-box center and fake-host selection regressions also passed again. The temporary final checker was removed.
- STATE.md records this implementation with commit `—` and explicitly notes that manual CAD testing and a commit are pending; no previous commit was attributed to this new change.

## Not done

- No AutoCAD/APPLOAD/GUI run; no drawing was opened, saved, or plotted.
- No commit, staging, or push. `.gsd/dispatch-isolation-sentinel.json` was not staged.
- ROADMAP.md was not changed. STATE.md was updated only by the orchestrator after verification.

## Self-check

PASSED. `D:/cty566/kcs-tool/autolisp/hoang_566.lsp` is the only implementation file changed and is present on disk.
