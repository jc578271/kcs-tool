---
status: complete
quick_id: 261021-p5l
phase: 261021-p5l
plan: 01
subsystem: autolisp-gui
tags: [autolisp, dcl, gui, settings, migration, offline-check]
requirements: [P5L-01, P5L-02, P5L-04, P5L-05, P5L-06]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
decisions:
  - Keep native fixed DCL; resizing (P5L-03) waived by the user.
  - One canonical selection (*GUI-LAY* / *GUI-ROWS* / *CPDG-RAD* / *CPDG-OFF*) feeds both geometry and quantity; *LT-* values are derived aliases.
  - Canonical H566_GUI_SETTINGS_V1 snapshot with explicit nil; legacy dual-input store migrated in-product without prompts or loss.
metrics:
  duration: single session
  completed: 2026-10-21
  tasks: 3
  files: 3
  commit: c3e7561
---

# Quick 261021-p5l: three-tab shared station GUI

## One-liner

Native AutoLISP/DCL GUI rebuilt as three fixed tabs over one shared station selection,
with count-only multi-layer fields, a transactional layer subdialog, one operation per
button, a transactional all-input Clear all, and one canonical migrated settings store.

## Implemented

- **Three main dialogs** (`station_gui`, `kcs_gui`, `lt_gui`) with the same literal tab keys
  `tab_station` / `tab_pld` / `tab_kl` and labels Ly trinh / Ve hinh / Tinh KL. Page ids are
  `station` / `pld` / `kl`; a page switch returns 4 and keeps every input.
- **Shared common inputs**: Lý trình, Dóng TK (live ENAMEs plus layers), positive typed
  Bán kính, and the read-only signed Khoảng cách X (`gui-dx-text`). Geometry scans
  (`c:GIUAK98`, `c:BIENK98`, `c:CPDG`, `cp-st-cens`) and `lt-gui-run`/`cpg-export` read the
  same values; the numerical engine and `cpg-export` signature are unchanged. Standalone
  command-line picks remain local to each command (CPDGX still uses its explicit picks).
- **Count-only values**: Nối nét thấp, K98, Lề GC, Mặt đường and KL show `itoa (length ...)`
  including `0`; stored values remain comma layer-name strings (KL stays a list).
- **Layer subdialog** (`layers_gui`): vertical `list_box`, Thêm, Xóa trường, Đóng. Add builds
  candidates locally, de-duplicates case-insensitively with `tb-lay-share`, and commits only
  after Enter; Esc rolls the entire Add back and returns to the same list or main page.
  Field Clear all removes only that field (KL uses `*LT-KL*`) and restores it with a warning
  when the store write fails.
- **Direct operation buttons**: `op_giuak98`, `op_bienk98`, `op_danhcap`, `op_cpdg` dispatch
  through the whitelisted `gui-op`; the scan window is fully collected before `*GUI-FROM*` /
  `*GUI-WIN*` are set, and exactly one existing command runs. Only the two window prompts are
  guarded. The native command is called directly, so its own `*error*` handler owns undo/view/
  system-variable cleanup and a native failure propagates out of H566 instead of being
  swallowed or reported as GUI success (a failing command may therefore end the command).
  Unknown keys fail closed; legacy tick data is ignored and never emitted.
- **Main Clear all** on every tab: snapshots and clears all inputs, transient references,
  legacy aliases/ticks and pending migration, keeps the current page (station default),
  persists an explicit-empty canonical snapshot, and restores everything with a named warning
  on a failed store write. No command, entity, undo or file edge is touched.
- **Conflict entry**: an unresolved legacy conflict is resolved before the main dialog. Cancel
  (or an unavailable conflict dialog) ends that H566 attempt with no main dialog, operation or
  store write, and both candidate sets remain in `*H566-MIG*`. Choosing a side applies it,
  saves, and then opens the main dialog normally.
- **Settings**: one canonical `H566_GUI_SETTINGS_V1` with `("h566-ver" 1)`, all seven layer
  keys (explicit nil when cleared), `cpg-rad`, `cpg-off`, `lt-kl`, `page`. Load validates the
  whole snapshot as data (never `eval`), assigns every owned field including nil, maps legacy
  `lt` to `kl`, and derives the `*LT-*` aliases. Legacy one-sided/identical data merges
  without loss; conflicting PLD/old-Ly-trinh sets are preserved in `*H566-MIG*` and shown in
  `common_conflict` with Dùng PLD / Dùng Ly trinh cu / Hủy. Cancel keeps both sets and writes
  nothing; a remembered offset survives only with its matching pair. Load happens once per
  session; saves happen on Close, page change, accepted field/add and before an operation.

## Changed files

- `autolisp/hoang_566.lsp` — GUI/settings region rewritten (shared state, pages, pick/Add
  transactions, direct operations, reset, migration); geometry/CSV code untouched.
- `autolisp/hoang_566.dcl` — five dialogs (`station_gui`, `kcs_gui`, `lt_gui`, `layers_gui`,
  `common_conflict`), fixed layout, no resize controls; tab labels `Lý trình` / `Vẽ hình` /
  `Tính KL` and the layer-list button `Xóa hết`.
- `scripts/check_kl_export.py` — extended existing bounded-evaluator checker: queued DCL
  sessions that execute the real registered callback text, shared-selection/handoff tests,
  count/list/Esc/field-clear tests, direct-operation and reset/restart tests, canonical and
  legacy settings tests, DCL encoding/layout assertions. All prior geometry/CSV/view/undo/
  tail checks retained.

## Verification (headless only)

```
.venv/Scripts/python.exe -B -X utf8 scripts/check_kl_export.py
PASS: ... (real Lisp defuns with stubbed dialog/pick/storage/operation edges)
OFFLINE ONLY: bounded helper evaluation with host stubs; AutoCAD was not run and no drawing
or live entity was read
```

```
git diff --check -- autolisp/hoang_566.lsp autolisp/hoang_566.dcl scripts/check_kl_export.py
(clean)
```

Encoding verified: `.lsp` and `.dcl` each keep one UTF-8 BOM with CRLF-only line endings;
`check_kl_export.py` stays UTF-8/LF. `git diff --check` reports only git's own
LF-will-be-replaced notice for the checker.

Follow-up coverage added in `ce20a49`: the real `c:H566` with a queued `common_conflict`
Cancel shows only that dialog, writes nothing, prompts nothing, keeps the original store text
and the six-element `*H566-MIG*` tuple, and leaves `Lý trình`/`Dóng TK` unchanged; choosing
`use_pld` then opens `kcs_gui`, clears the tuple and saves. `gui-op` is asserted to contain no
`vl-catch-all-apply` after the native dispatch, to guard exactly the two window prompts, and a
stub command failure escapes unchanged instead of being swallowed. The checker output above is
the post-fix run.

## Commits

- `c3e7561` — `feat(261021-p5l): three-tab shared station GUI with layer lists`
- `ce20a49` — `fix(261021-p5l): honor conflict cancel and native operation errors`

Deviations: the three plan tasks were implemented and verified as one atomic change because
they share the same rewritten GUI region; splitting them would have produced commits that do
not load or pass the checker. The single commit is green and touches only the three declared
files. The pre-existing `.gsd/dispatch-isolation-sentinel.json` modification and the untracked
plan file were left untouched.

## Fixed during execution

- `gui-field-bind` rejected the Bán kính label, so the station Nhập button would never prompt:
  now accepts `Bán kính` alongside the common keys.
- `gui-lay-add-live` read and wrote `*GUI-LAY*` for the KL field instead of `*LT-KL*`: now
  seeds from `gui-field-layers` and commits KL to `*LT-KL*`.
- `gui-snap-ok` rejected every canonical Lý trình/Dóng TK layer string (it normalized a string
  as if it were a list) and rejected a canonical nil page emitted before any dialog opened:
  both now validate correctly.
- Checker harness only: `listp` accepts dotted pairs, callback quotes are unescaped before the
  bounded reader, queued pick/point/corner exceptions raise like native Esc, and
  `vl-catch-all-apply` can reach environment callables.
- Follow-up `ce20a49`: cancelling the legacy conflict used to fall through into the main
  dialog because the entry loop reset `rc`; the entry now ends the attempt while
  `*H566-MIG*` is pending. `gui-op` used to wrap the whole native command in
  `vl-catch-all-apply`; it now guards only the window prompts and calls one command directly,
  leaving cleanup to the command-local `*error*` handlers.

## Not performed

- **Manual AutoCAD GUI UAT was NOT performed.** No AutoCAD, GUI, COM, MCP, APPLOAD/NETLOAD,
  DWG read/export, real `getenv`/`setenv`, drawing or template mutation occurred. The mock
  passes are not native host evidence.
- **Resizing (P5L-03) is WAIVED BY THE USER** ("Giữ DCL, bỏ kéo giãn"). No resize control,
  DLL, managed GUI stack or dependency was added.
