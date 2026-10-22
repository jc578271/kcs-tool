---
status: verifying
trigger: "H566 CPDG không bo khi layer dóng TK tắt; LAYON dóng TK thì bo được"
created: 2026-10-22
updated: 2026-10-22
host_uat: pending
---

## Current Focus

hypothesis: Source and bounded offline tests reproduce a visibility-dependent reference gate: native Crossing omits the off-layer TK guide, while the database scan finds it and the original gui-zone-has then rejects it. This matches the user's off/LAYON comparison; native acceptance remains unverified.
next_action: Ask the user to reload autolisp/hoang_566.lsp on a drawing copy, leave Dóng TK off and retry the same H566 -> CPDG selection. Confirm whether bo succeeds and the guide layer stays off. No host action or user approval has occurred in this session.

## Symptoms

expected: CPDG uses the configured TK guide as a geometric reference without requiring LAYON, preserving selected source geometry, radius and independent calibrations.
actual: All five stations are skipped and CPDG cannot bo. LAYON of Dóng TK makes bo work.
error: "Không có dóng tim khớp X lý trình trong vùng chọn. Không thấy lý trình khớp dóng trong cửa sổ. CPDG dừng."
timeline: Unknown; reported 2026-10-22. Starting branch v1.4, HEAD 40d9799, clean worktree. No last-known-good revision established.
repro: H566 -> CPDG -> two zone corners with Dóng TK off; compare after LAYON of that layer.

DATA_START
trong auto lisp, khi tôi chọn cpdg nó bị lỗi, tôi không bo được. khi tôi layon dóng TK lên mới bo được
Command: H566
Ba trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.
Góc thứ nhất của vùng quét:
Góc còn lại:
CPDG: đọc nét mặt cắt
Bỏ qua lý trình KM121+079.32: không có dóng khớp X trong zone và bán kính.
Bỏ qua lý trình KM121+081.07: không có dóng khớp X trong zone và bán kính.
Bỏ qua lý trình KM121+082.01: không có dóng khớp X trong zone và bán kính.
Bỏ qua lý trình KM121+080.00: không có dóng khớp X trong zone và bán kính.
Bỏ qua lý trình KM121+081.42: không có dóng khớp X trong zone và bán kính.
Không có dóng tim khớp X lý trình trong vùng chọn.
Không thấy lý trình khớp dóng trong cửa sổ. CPDG dừng.
DATA_END

## Constraints

- GSD debug workflow active. No staging, commit, push, reset or stash.
- No AutoCAD/GUI/DWG/MCP host actions; no automatic checkpoint approval. Offline tests are not native drawing acceptance.
- Preserve source entities, layer visibility, captured source scope, positive radius, independent station/TK offsets, ambiguity refusal and undo cleanup.
- Reuse existing helpers and headless checkers; no new dependencies.

## Evidence

- GitNexus query attempted: kcs-tool is not indexed. Direct live-source/caller search used; no indexing or unrelated repository access.
- Actual flow: gui-op -> gui-capture (native ssget "C") -> c:CPDG -> cp-st-cens -> cp-st-dongs -> bc-records (ssget "X") -> gui-zone-has. The original final predicate required ssmemb in the visible Crossing set even for a hidden reference guide.
- All six callers traced: c:DANHCAP, bc-gather, bc-records, kg-text-xs, and the Text TK/station gathers in cp-st-dongs. Correction to the initial investigator report: not all six use X; DANHCAP and kg-text-xs can use C. The shared gate is still the root location to fix.
- Existing checker model now distinguishes visibility: Drawing.lay_state makes C omit off/frozen layers, while X still finds their entities.
- Original RED: `FAIL: a guide on an off layer must stay in the selected zone` (exit 1).
- Parent acceptance rejected the intermediate broad hidden-entity/bounding-box fallback: `FAIL: a hidden guide in another drawing space must stay excluded` (exit 1). That intermediate implementation is superseded; it is NOT the final patch.
- Final fallback applies ONLY to the configured Dóng TK layer, only when off/frozen, and only in the same DXF 410 layout as the captured selection. Existing tb-segs and kg-clip-y test actual guide segments against the picked UCS window, not WCS bbox overlap. Unselected non-guide sources retain exact native membership.
- Regression checks: off-layer guide absent from C but present in X; real cp-st-dongs resolves its station; wrong-layout guide, hidden non-guide source, diagonal whose bbox alone overlaps, and outside-window guide all excluded. Rotated UCS handled at the membership predicate. Frozen guide resolves without THAW. Empty GUI zone refuses. Layer states unchanged by predicates/resolver.
- Full real c:CPDG body under the bounded host with TK off: four BOUNDARY requests at the same four seeds as the visible-guide case; hidden guide is NOT a BOUNDARY wall; original source snapshot unchanged; TK layer remains off; owned undo group closed.
- Final parent runs: `PYTHONUTF8=1 uv run python scripts/check_kl_export.py` PASS (exit 0); `PYTHONUTF8=1 uv run python scripts/check_low_line.py` PASS (exit 0); `git diff --check` clean. The export checker also verifies one UTF-8 BOM and CRLF-only Lisp/DCL.
- Existing legacy checker failure independently confirmed: `PYTHONUTF8=1 uv run python scripts/check_cpdg_boundary.py` -> `FAIL: missing defuns: cp-gui-seed, cp-gui-rows` (exit 1). The initial investigator recorded the same failure before the patch. Its evaluator is still reused by the live export checker; repairing the retired standalone main is outside this fix.
- No native host, DWG or GUI was run. Synthetic geometry and host stubs do not prove acceptance on the user's drawing.

## Eliminated / unchanged

- No radius or calibration relaxation: original independent signed offsets, positive radius and ambiguity handling are unchanged. The user's exact native geometry/settings were not read.
- No LAYON/THAW workaround, no layer-state write, no new geometry engine or source edit.

## Resolution

root_cause: The shared gui-zone-has predicate treated a display-aware Crossing selection as authoritative even for the configured TK reference. The off-layer guide existed in the X database gather but failed membership, leaving no station-qualified candidates. This source/offline reproduction matches the user's LAYON comparison; native verification is pending.
fix: gui-zone-has retains captured membership for sources and permits only hidden configured TK references whose straight segments actually meet the picked UCS window in the same drawing layout. It reuses tb-segs and kg-clip-y; layer state, radius and calibration logic are untouched.
verification: Two live headless checkers PASS after recorded RED cases; full CPDG body covered with TK off and preserved sources/settings. Legacy check_cpdg_boundary main still FAILS on two already-retired helpers. Native UAT pending; no approval inferred.
files_changed: autolisp/hoang_566.lsp; scripts/check_kl_export.py; .planning/debug/cpdg-off-tk-layer.md. Changes uncommitted.
