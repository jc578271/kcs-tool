---
phase: quick-261026-h1b
plan: "01"
status: complete
native_uat: user_confirmed
completed: 2026-10-26
commits: 0
---

# H566 registration circle

## User decision

Replace the H566 text tag with a circle using the already-entered radius, on exact layer `H566_vongtron`, separate from the endpoint dots. Overlap is explicitly permitted; the abandoned proxy/text-placement investigation is not a prerequisite.

## Implementation

Both plan tasks are complete. Registration creates the two unchanged yellow endpoint SOLIDs on `H566_lytrinh` and one native CIRCLE on `H566_vongtron`. Its center is the existing canonical registered center: the original upper guide endpoint, not an invented midpoint or the separately calibrated axis. Its radius is exactly the accepted shared `*CPDG-RAD*`; no extra prompt, default or scale was added. A common finite-positive radius rule guards mutation.

The one-shot circle writer replaces the former text-placement loop. Registration no longer prepares obstacles, measures old text boxes or searches 32 candidate positions. Other source-matching/spatial helpers are preserved. All five instrumented registration-placement work counters are zero.

H566REG V2 identity and TAG role are retained. Readers accept new circle tags and legacy text tags, including fresh-host reload. Missing TAG retains the existing valid-endpoint-pair contract. Same-key replacements validate new output before retiring owned old dots/tags/circles/stale guides; nil/read-back/raised partial-creation failures preserve the previous good set. Layer/space/ownership guards remain, and the source drawings are not repaired or altered. `H566_vongtron` is annotation-only at shared engineering-source admission, so circles do not become boundary/KL/coordinate-report inputs; ordinary circles on engineering layers remain eligible.

Implementation files:
- `autolisp/hoang_566.lsp`
- `scripts/check_kl_export.py`
- `scripts/check_h566_registration_perf.py`
- `scripts/check_h566_activex.py`
- `scripts/check_cpdg_boundary.py`

The existing dirty DCL and `scripts/check_low_line.py` were unchanged. Prior X/elevation, highest-position TK and VLAX fixes were preserved. LSP retains one UTF-8 BOM and 9,881 CRLF-only lines; DCL retains its original dirty bytes and BOM/CRLF.

## Verification

RED: real GUI registration produced `SOLID, SOLID, TEXT` instead of the requested CIRCLE. A second regression exposed a raised second-dot failure leaving an attempted new marker. Corresponding regressions now pass with real evaluated production defuns and synthetic host contracts.

The executor ran all five commands successfully:
- `uv run --no-sync python -X utf8 scripts/check_kl_export.py`
- `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py`
- `uv run --no-sync python -X utf8 scripts/check_low_line.py`
- `uv run --no-sync python -X utf8 scripts/check_h566_activex.py`
- `uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py`

Parent independently reran the KL and registration-performance checkers and `git diff --check`: PASS. Cases cover the GUI radius-to-writer-to-fresh-reader path, proxy overlap without clearance prerequisites, exact center/radius/layers, legacy and repeated replacement, source isolation, invalid radius, metadata/creation failures and ownership/space protection. These are offline bounded-evaluator/API-contract checks, not native acceptance or a full lint/pytest result.

No staging, commit, push, branch/reset/worktree changes, installs, external review, host/DWG/GUI/MCP/Excel access or source CSV writes occurred. Branch remains `v1.4`; HEAD remains `7e0bb797f20d6fc5038cd25cd4f5b371a78837de`.

## Native user confirmation and commit request — 2026-10-26

The user answered the manual checkpoint: `tôi test đã ok, commit all cho tôi`. This is genuine native user confirmation that the tested circle-marker behavior is OK, and explicit authorization to commit all current changes. It is not an independent per-case numeric or Undo audit; no native host action was performed by this session. The earlier automated task notifications were not used as approval. Commit all was requested only after implementation and the user test; no push was requested.
