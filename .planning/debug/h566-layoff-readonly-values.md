---
status: awaiting_human_verify
trigger: "trong autolisp, hiện tại nếu tôi layoff dóng tk hoặc text tk, hoặc lý trình, thì sẽ mất khoảng cách ngang chỉ đọc, tôi muốn lưu 2 giá trị này dù có bị layoff"
created: 2026-10-27
updated: 2026-10-27
---

## Current Focus

reasoning_checkpoint:
  hypothesis: "gui-snap-save writes the live X calibration to H566_GUI_SETTINGS_V1 but never stores it in *CPDG-OFF*/*CPDG-TK-OFF*. When the source layers are LAYOFF, the live measurement returns nil, the in-memory fallback is nil, and the next save overwrites the stored scalar with nil - so the two read-only rows blank out and the persisted value is destroyed."
  confirming_evidence:
    - "DCL: the two read-only rows are v_dx (Dóng - lý trình) and v_dx_tk (Dóng - Text TK), fed by gui-dx-text/gui-tk-dx-text."
    - "station-gui-fill refreshes them from gui-dong-dx/gui-tk-dx, which use gui-src -> cp-source-visible-p; an off/frozen layer returns nil."
    - "gui-dx-text/gui-tk-dx-text fall back to *CPDG-OFF*/*CPDG-TK-OFF*."
    - "Offline repro: visible pair measured 0.000/5.000 and the store received them, but the in-memory scalars stayed nil; after layering off all three sources the rows showed '' and the second save rewrote cpg-off/cpg-tk-off to nil."
  falsification_test: "If the in-memory scalars were populated from the live measurement, the LAYOFF refresh and the next save would retain the recorded numbers."
  fix_rationale: "Make gui-snap-save seed each unset in-session scalar from a successful live measurement before writing; the existing fallback then displays and rewrites the last accepted pair when sources are hidden. Field pick/clear still set the memory to nil first, so an explicit change is never stale."
  blind_spots: "Only source-layer visibility was simulated; no live AutoCAD DWG was touched."
  candidate_causes:
    - "[code] gui-snap-save persists but does not cache the scalar, so hidden sources blank and destroy it"
    - "[config] saved snapshot could have been rejected on load (ruled out: load path round-trips in existing regression)"
    - "[environment] layer LAYOFF state in a real DWG (symptom trigger, not the defect)"
  and_gate: "yes - the row blanks only when the display path fails (hidden source) AND the save path then writes the nil fallback; fixing only the display would still destroy the stored value."

hypothesis: CONFIRMED and fixed - see reasoning_checkpoint and Resolution.
test: Offline harness scripts/check_kl_export.py (new case_hidden_source_keeps_calibration plus every existing case) and the three other offline LISP checks.
expecting: All pass; the two rows and H566_GUI_SETTINGS_V1 keep the recorded values while sources are off, and explicit pick/clear still replaces them.
next_action: manual AutoCAD UAT - load hoang_566.lsp, register the pair, LAYOFF the three layers, reopen H566, confirm v_dx/v_dx_tk still show numbers

## Symptoms

expected: Keep the two existing read-only values when the design guide, design text, or station layer is LAYOFF; determine their exact field names from the code, not assumptions.
actual: The user reports that horizontal-distance read-only information is lost when those source layers are LAYOFF.
errors: No error message supplied; the symptom is missing values.
reproduction: Read or register a section, LAYOFF the design guide/design text or station source layer, then reopen or refresh the AutoLISP dialog.
timeline: Reported on the current v1.4 branch; exact first occurrence unknown and not needed before code investigation.

## Constraints

- Work started through gsd-debug; keep the debug record in sync.
- Smallest root-cause fix using existing storage and helpers; no speculative framework or new dependencies.
- Do not change visibility, unlock layers, or erase/alter source geometry to restore metadata.
- Preserve manual host checkpoints. Do not access AutoCAD, GUI, real DWGs, PLD, or source templates in this session.
- Add the smallest runnable regression check using the repository's existing test approach.
- Do not commit, push, or publish anything; no user authorization for those actions.
- User-facing text must be Vietnamese.

## Eliminated

- hypothesis: The saved snapshot is rejected on load, so the value never returns after restart
  evidence: The existing regression round-trips H566_GUI_SETTINGS_V1; the repro shows the first save wrote valid numbers and only the later off-layer save replaced them with nil.
  timestamp: 2026-10-27

- hypothesis: The defect is in the DCL or tile refresh alone
  evidence: gui-dx-text already falls back to the scalar; the fallback is empty because the scalar was never populated in-session, and the save path then destroys the stored value.
  timestamp: 2026-10-27

## Evidence

- timestamp: 2026-10-27
  checked: autolisp/hoang_566.dcl plus the v_dx/v_dx_tk callers in hoang_566.lsp
  found: The two read-only rows are "Dóng - lý trình" (v_dx) and "Dóng - Text TK" (v_dx_tk). station-gui-fill sets them from gui-dx-text/gui-tk-dx-text.
  implication: The stored quantities are the cpg-off and cpg-tk-off scalars, not separate DWG metadata.

- timestamp: 2026-10-27
  checked: gui-dong-dx, gui-tk-dx, gui-src, gui-dx-text, gui-tk-dx-text
  found: All live measurements go through gui-src, which returns nil when cp-source-visible-p is false. The display falls back to *CPDG-OFF* / *CPDG-TK-OFF*.
  implication: The fallback cache is the only retention mechanism, so it must hold the last good measurement.

- timestamp: 2026-10-27
  checked: every assignment of *CPDG-OFF* / *CPDG-TK-OFF* and gui-snap-save
  found: The scalars are only loaded from the env store, cleared (pick/clear/migrate/clear-all), or restored on failure. gui-snap-save never assigns the live measurement back to them; it only writes it to H566_GUI_SETTINGS_V1.
  implication: The in-session cache is always stale/nil, and the save path destructively writes nil when a source is hidden.

- timestamp: 2026-10-27
  checked: Offline repro through scripts/check_kl_export.py host stubs
  found: Visible pair measured 0.000/5.000; store got them; memory stayed nil. After layer state off on DONG/LYTRINH/TEXTK, both rows returned "" and the next save wrote ("cpg-off" nil) ("cpg-tk-off" nil).
  implication: Confirms both the display loss and the destruction of the previously valid recorded values.

- timestamp: 2026-10-27
  checked: gui-field-pick, gui-clear-field, gui-clear-all, gui-mig-apply
  found: Every explicit change already sets the affected scalar to nil before the next save, so adopting a successful measurement as the cache cannot serve a stale value after an explicit change.
  implication: Safe to fix inside gui-snap-save without touching per-field invalidation.

## Resolution

root_cause: >-
  gui-snap-save persisted the live X calibration to H566_GUI_SETTINGS_V1 but
  never seeded the in-session *CPDG-OFF* / *CPDG-TK-OFF* scalars. With the
  source layers LAYOFF, gui-src/cp-source-visible-p returns nil, so the two
  read-only rows (v_dx, v_dx_tk) fell back to nil and showed blank; the next
  save then wrote ("cpg-off" nil) and ("cpg-tk-off" nil), destroying the
  previously recorded values even across a restart.
fix: >-
  In gui-snap-save, when a live gui-dong-dx / gui-tk-dx measurement succeeds
  and no value is recorded yet, store it in the corresponding in-session
  scalar before writing the snapshot. When the measurement fails (hidden/off
  source), the existing value is written and displayed instead of nil.
  gui-field-pick, gui-clear-field, gui-clear-all and gui-mig-apply already set
  the affected scalar to nil first, so an explicit change or clear is never
  hidden behind the cache.
verification: >-
  Offline only (AutoCAD not run). scripts/check_kl_export.py: new
  case_hidden_source_keeps_calibration passes and the full existing suite
  passes; scripts/check_h566_activex.py, scripts/check_cpdg_boundary.py and
  scripts/check_low_line.py all pass. A standalone repro before the fix showed
  '' and ("cpg-off" nil) after LAYOFF; after the fix it shows 0.000/5.000 and
  keeps both stored scalars. Host UAT still pending.
files_changed:
  - autolisp/hoang_566.lsp (gui-snap-save)
  - scripts/check_kl_export.py (case_hidden_source_keeps_calibration + main)
