---
status: awaiting_human_verify
trigger: |
  tôi chạy autolisp trên autocad 2014 nhưng bị lỗi
  Command: H566
  Ba trang Ly trinh / Ve hinh / Tinh KL dÃ¹ng chung lÃ½ trÃ¬nh, dÃ³ng TK, bÃ¡n kÃnh vÃ  khoáº£ng cÃ¡ch X.
  Chá»n máº«u LÃ½ trÃ¬nh:
  Nguá»“n Ä‘ang áº©n. HÃ£y LAYON/THAW trÆ°á»›c khi chá»n máº«u.
  Há»§y chá»n. Giá»¯ nguyÃªn.
  Chá»n máº«u LÃ½ trÃ¬nh:
  Nguá»“n Ä‘ang áº©n. HÃ£y LAYON/THAW trÆ°á»›c khi chá»n máº«u.
  Há»§y chá»n. Giá»¯ nguyÃªn.
  Command:
created: 2026-10-26
updated: 2026-10-26
---

## Current Focus

hypothesis: A visible registration circle on H566_vongtron produces the reported hidden-source warning. This code path is reproduced offline; the actual entity selected by this user is unknown. Mojibake is a separate legacy source-encoding issue.
test: Reload the updated LSP manually on AutoCAD 2014 and select the intended TEXT/MTEXT station label. If still refused, capture the new message including the picked layer.
expecting: Picking H566_vongtron reports the actual output-layer reason and re-prompts; picking an eligible station label next accepts it. Truly hidden/off/frozen sources remain blocked.
next_action: await user-run AutoCAD 2014 reload and sample-selection log; do not auto-approve host UAT

## Symptoms

expected: H566 accepts an eligible visible station sample and displays readable prompts on AutoCAD 2014.
actual: Station sample selection reports hidden source and cancels twice. Vietnamese prompts are mojibake.
errors: Warning advising LAYON/THAW, followed by cancellation. No AutoLISP exception shown.
reproduction: Run H566 on AutoCAD 2014, choose the station sample, select an object, retry.
timeline: Not supplied by the user. Source history is evidence about code changes only, not this user's exact failure timeline.

## Constraints

- GSD session started before repository changes. The user subsequently requested "commit all", authorizing a local commit of all changes; push remains unauthorized.
- No AutoCAD/Excel/GUI calls, DWG access, automatic LAYON/THAW, or source-data alteration.
- Keep hidden-source protection and existing geometry/numeric behavior.
- Native checkpoints remain manual.

## Evidence

- The original cp-source-visible-p rejects H566_vongtron regardless of visibility. cp-gui-lay-of translated every source rejection into the same hidden-source warning.
- Registration creates CIRCLE entities on H566_vongtron near the station/guide location. An accidental output-marker pick is a plausible trigger, not a confirmed observation of this user's selection.
- h566-read synthesizes group 60 from the ActiveX Visible property. Absence of optional DXF group 60 is not the defect in this current implementation.
- All cp-gui-lay-of callers were traced: gui-lay-add-live, cp-gui-pick-layer, and cpg-pick. All now handle the retry result without persisting it as a layer or accepting it as a source.
- The source visibility predicate has multiple geometry-scan callers. Its accepted source set has not been widened; the existing output-layer rejection is shared through cp-output-layer-p.
- Parent replay of the HEAD cp-gui-lay-of and cpg-pick with a visible H566_vongtron circle reproduced both LAYON/THAW and cancellation before the next queued pick. The new regression verifies retry-to-Enter, retry-to-station, retry-to-guide, and the cp-gui-pick-layer path.

## Encoding Disposition

The initial delegated patch converted 2970 non-ASCII characters in literals to single-backslash Unicode escapes and changed the Python evaluator to decode them. No native or authoritative evidence established those reader semantics on AutoCAD 2014. That entire conversion and the evaluator changes were removed before completion. Offline decoding must not be used as evidence of host support.

The source LSP and DCL remain in their original UTF-8/BOM format; existing role keys, snapshots, text handling, and Unicode data are unchanged. Only the two selection-refusal diagnostics use ASCII Vietnamese for legacy readability; the hidden-source diagnostic also includes the actual layer. Full command/dialog mojibake is NOT fixed.

References checked:
- Autodesk AutoLISP compatibility: Unicode string support introduced with AutoCAD 2021: https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Customization/files/GUID-31FD1A96-C002-434E-8684-63D50BE0CF94.htm
- Autodesk string-control documentation lists backslash, quote, escape, newline, return, tab, and octal escapes; it does not establish arbitrary single-backslash Unicode decoding: https://help.autodesk.com/cloudhelp/2023/ENU/AutoCAD-AutoLISP/files/GUID-C8E55E82-0104-4305-95E5-1671628A2FF3.htm

## Resolution

root_cause: Confirmed code defect: source-role rejection was reported as invisibility and cancelled the sample-picking transaction. The exact user-selected entity remains unknown.
fix: Shared output-layer helper; distinct ASCII diagnostic and retry sentinel for marker picks; every pick caller handles retry; hidden-source warning includes the picked layer. Existing visibility and geometry guards preserved. No whole-file encoding conversion.
verification: Five existing offline checkers passed; native AutoCAD 2014 validation NOT RUN. Final check_cpdg_boundary and check_kl_export rerun after diagnostic/test adjustments passed; git diff --check passed. Initial ad-hoc replay used incompatible evaluator string classes and failed with KeyError, then was corrected to use kl.ev consistently; corrected old/new replay passed.
files_changed:
  - autolisp/hoang_566.lsp
  - scripts/check_cpdg_boundary.py
  - scripts/check_kl_export.py

## Verification Commands

- python -X utf8 scripts/check_cpdg_boundary.py — PASS
- python -X utf8 scripts/check_kl_export.py — PASS
- python -X utf8 scripts/check_h566_activex.py — PASS
- python -X utf8 scripts/check_h566_registration_perf.py — PASS
- python -X utf8 scripts/check_low_line.py — PASS
- git diff --check — PASS

All checks use synthetic host contracts/bounded helper evaluation. No native CAD geometry, source drawing, dialog, or actual host encoding was verified.

## Manual Checkpoint

1. APPLOAD D:/cty566/kcs-tool/autolisp/hoang_566.lsp on the user's own AutoCAD 2014 session; run H566.
2. Select a registration circle: expect an ASCII message naming H566_vongtron and a re-prompt, not LAYON/THAW or immediate cancellation.
3. Select the actual station TEXT/MTEXT on the next prompt: expect acceptance. Enter should still cancel without replacing the stored selection.
4. If a non-marker is still refused, send the complete new log with its layer name. Do not assume the layer is actually hidden merely from the old message.
5. Existing command/dialog mojibake still requires a separate verified legacy-encoding solution. Do not automatically transcode role keys, source data, or DCL using an assumed machine codepage.
