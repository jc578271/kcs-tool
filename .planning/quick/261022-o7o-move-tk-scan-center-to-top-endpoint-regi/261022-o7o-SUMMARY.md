---
phase: quick-261022-o7o
plan: "01"
subsystem: autolisp+kcs-checkers
tags: [hoang-566, xdata, marker-registration, tk-guide, offline-checker]
status: complete
native_uat: pending
uncommitted: true
requirements: [QUICK-261022-o7o]
key-decisions:
  - "Registration is marker-only: two yellow ACI-2 SOLID dots at the original endpoints plus one yellow H566 TEXT; nothing is copied, clipped or extended."
  - "Durable V2 H566REG payload carries station handle, source-guide handle, original layer, station layer/identity, both endpoints and the calibrated axis X separately."
  - "Every scan centre is the original guide upper endpoint; the calibrated axis X travels alongside registered rows for K98/CPDG classification."
  - "Register stays on Lý trình; Vẽ dóng TK is a separate Vẽ hình action that reads only persisted markers and writes tb-line-data on H566_<original layer>."
  - "Re-registration with changed endpoints retires only that key's stale owned GUIDE; Draw repeats replace the key's line."
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
    - scripts/check_cpdg_boundary.py
metrics:
  tasks: 2
  completed: 2026-10-22
---

# Phase quick-261022-o7o Plan 01: TK scan centre on the original upper endpoint, marker-only registration and a separate Draw TK guide

## One-liner

Đăng ký now writes durable endpoint markers only (yellow dots + H566 tag) and every scan circle centres on the original guide's upper endpoint; a new Vẽ dóng TK button on Vẽ hình draws lines from those markers on `H566_<original layer>`.

## What changed

### `autolisp/hoang_566.lsp`
- `cp-reg-xdata` / `cp-reg-marks` / `cp-reg-owned` / `cp-reg-app-of` — schema-V2 marker payload `(1000 "V2") (1000 role) (1000 stag) (1000 sguide) (1000 olay) (1000 tlay) (1000 ident) (1010 top) (1010 bot) (1040 axis)`; roles `TOP`, `BOTTOM`, `TAG`, `GUIDE`.
- `cp-reg-one` (replaces the copy/clip flow) — reads the original guide's first/last endpoints only, orders by Y, refuses degenerate or non-unique upper cases, creates the new dot/tag set before retiring the previous owned set for that station+guide key, and cleans up only its own partial attempt.
- `cp-reg-tag-put` — yellow ACI-2 `H566` text one tag-height above/right, bounded to 32 diagonal steps, clearance against zone boxes and earlier tags of the same batch.
- `cp-reg-dot` — yellow ACI-2 SOLID dot (half-size 0.15 tag heights) at a stored endpoint.
- `cp-reg-dongs` — resolves each registered record independently through `cp-st-resolve` (keeps calibrated axis X and station identity, avoids duplicate-axis ambiguity).
- `cp-reg-cens` — projects the stored upper endpoints and de-duplicates coincident centres.
- `c:GIUAK98` — Register keeps its Lý trình entry and scan but now calls `cp-reg-one` per resolved row; no copy, clip, EXTEND or source write. Reports the registered-section count.
- `c:H566DONGTK` (new) — Vẽ dóng TK reads `cp-reg-recs` only (no source scan, no `cpg-off` rediscovery), requires both dots selected in the same drawing space, writes one `tb-line-data` LINE per key on `H566_<original layer>`, replaces the key's previous owned GUIDE, and diagnoses lone/duplicated/legacy markers without pairing by proximity.
- `gui-actions` / `gui-op` — `op_dongtk` action tile and `"dongtk"` whitelist/dispatch.
- `cp-k98-buckets` / `cp-k98-jobs` / `kb-out-sides` — final registered-rows argument maps each centre to its calibrated axis X with conflict refusal; centre-only helper calls pass nil.

### `autolisp/hoang_566.dcl`
- `Vẽ dóng TK` (`op_dongtk`) exists only on `kcs_gui`; `Đăng ký` (`op_dangky`) and the single radius input stay only on `station_gui`.

### `scripts/check_kl_export.py`
- Fixtures register through the production writer (`cp-reg-one`), with drawing-level handles, SOLID/TEXT bboxes and unique created names; `entdel` removes a deleted attempt from the created set.
- Registration expectations are markers (2 dots + 1 tag per station), not copies; added checks for endpoint centres, yellow colour, `H566_<layer>` output, radius independence (nil/small/large), reversed order, failed tag creation cleanup.
- New Draw TK regressions: real `c:H566DONGTK` body draws exactly the stored endpoint pairs, a repeat replaces each key's line, deleted sources still draw, a changed re-registration retires the stale GUIDE, and lone-dot / duplicated-role / legacy-copy / unmarked entities are refused.
- Bulk, same-Y-column, nine-station, fresh-session rehydration and CPDG/KL circle expectations were updated to upper-endpoint centres.

### `scripts/check_cpdg_boundary.py`
- DCL placement contracts: `op_dongtk` only in `kcs_gui`, `op_dangky` only in `station_gui`, one of each.
- Register contract: `cp-reg-one` per resolved row, no EXTEND/TRIM/poly/line/entmake/entmod in `c:GIUAK98`.
- Draw contract: action tile, `"dongtk"` whitelist, `cp-reg-recs` + `tb-line-data`, no source rediscovery.
- Marker reader contracts updated (`cp-reg-marks`/`cp-reg-app-of`/`cp-reg-xdata`, `cp-reg-dongs` in CPDG, `cp-reg-dongs box txtlay`).

## Verification (offline, real defuns with host stubs)

| Command | Result |
|---|---|
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` | PASS |
| `uv run --no-sync python -X utf8 scripts/check_low_line.py` | PASS (unchanged) |
| `git diff --check -- autolisp/hoang_566.lsp autolisp/hoang_566.dcl scripts/check_kl_export.py scripts/check_cpdg_boundary.py` | clean |

Native files keep one UTF-8 BOM and CRLF only; `autolisp/hoang_566.lsp` parenthesis depth balances at 0.
`src/kcs_cli/main.py` is untouched (SHA256 `ac77c591e67351ae5d86c5e333d526b6cf20ed7183d8768626e8fbdd1c4d6689`).

## Deviations from plan

### Workflow

**1. [Override] No staging or commits**
- All changed files are left unstaged and uncommitted as instructed; GSD commit/state steps were skipped. `.planning/STATE.md`, `ROADMAP.md`, config and the isolation sentinel were not edited.

### Auto-fixed issues

**1. [Rule 1 - Bug] Register always reported a partial failure**
- `done` started nil, so the "Một số dóng chưa đăng ký được" warning printed even when every row registered. Now starts T and is cleared only by a failed `cp-reg-one`.

**2. [Rule 2 - Correctness] Stacked stations piled tags on one spot**
- Stations sharing one guide's upper endpoint placed identical tags. Tag clearance now also considers the batch's existing owned TAG boxes.

**3. [Rule 1 - Bug] Row index off-by-one in registration rows**
- `cp-reg-axis-at`, `cp-reg-cen-at` and `cpg-export` read axis from a 4-element row at index 4; corrected to 3.

**4. [Rule 2 - Correctness] Duplicate guide/station ambiguity**
- `cp-reg-dongs` resolves each record on its own and verifies the station handle, so two station texts on one guide stay distinct identities.

## Parent verification and corrections

The parent reran all three checkers. Correcting the synthetic host to native `entmake` return semantics first reproduced a real registration failure (`TypeError: unhashable type: 'list'` in the bounded host, corresponding to passing DXF data where AutoCAD expects an ENAME). Production dot/tag creation now obtains the entity via `entlast` only after successful `entmake`; the stub returns the DXF definition list. Application-filtered `entget` now also hides XDATA unless requested.

Additional root-cause fixes and executable checks:
- Failure of either dot cleans up the surviving half and leaves an existing valid registration unchanged.
- Register/Draw explicitly refuse frozen or locked output layers through existing `cp-lay-bad`; a locked-layer regression proves existing output remains unchanged.
- Radius-based KL assignment maps the upper-endpoint centre back to the calibrated axis X instead of using the centre's X. An oblique-guide CSV regression covers this distinction.
- Marker decoding requires expected entity type, expected H566 layer, complete identity strings and correctly ordered endpoints. Ownership cleanup shares that decoder; generated guides cannot become new registration sources.
- New helper loop variables are local, avoiding native AutoLISP dynamic-scope leakage.

All three offline checkers and `git diff --check` passed again after these corrections. The protected CLI SHA256 still matches. Native UAT remains pending; no host was used.

## Known gaps / non-blocking

- Tag placement tests bounding boxes of local captured obstacles and prior H566 tags, tries at most 32 diagonal positions, and refuses the marker set if none clears. Real text metrics, dense geometry and objects outside the captured region still need manual visual verification.
- Registration scans H566REG markers once per station to avoid tag overlap; fine at this tool's scale.

## Threat flags

None beyond the plan's threat model. Marker replacement is gated by the composite station+guide key, role and expected output layer; Draw refuses incomplete/mismatched payloads and never reads source geometry.

## Native UAT (pending — manual, on a user-opened disposable drawing copy)

1. Run `H566`, confirm `Đăng ký` is only on Lý trình and `Vẽ dóng TK` only on Vẽ hình.
2. Register a section whose label Y differs from the guide endpoints; confirm exactly two yellow dots on the original TOP/BOTTOM and one small yellow `H566` above/right with visible clearance; confirm no guide is copied/extended and the source is unchanged.
3. Restart the session (or reopen the drawing), then run CPDG / Tính KL and confirm the circle sits on the guide upper endpoint and the calibrated TK axis is still honoured.
4. Run `Vẽ dóng TK`; confirm each line joins the registered dots on `H566_<original layer>`; repeat and confirm no duplicate.
5. Move a source guide, re-register, and confirm the old generated line is retired and the next Draw uses the new endpoints.
6. Delete the source guide entities and confirm Draw still works (metadata-only), and that a lone dot or a legacy copy never becomes a line.

## Self-Check: PASSED

- `autolisp/hoang_566.lsp` — present, balanced, BOM+CRLF.
- `autolisp/hoang_566.dcl` — present, `op_dongtk` in `kcs_gui` only, BOM+CRLF.
- `scripts/check_kl_export.py`, `scripts/check_cpdg_boundary.py` — present and passing.
- All three offline checkers exit 0; scoped whitespace check clean.
- No commit hashes: changes intentionally uncommitted.
