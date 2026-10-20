---
status: awaiting_human_verify
trigger: |
  Command: H566
  Nhấp đúp tên bên trái để đăng ký nét. Thêm quét kẻ các đường đang tick trong vùng vừa chọn.
  Chọn nét cho Đường tự nhiên:
  Góc thứ nhất của vùng quét:
  Góc còn lại:
  CPDG: đọc nét mặt cắt
  CPDG: đọc U
  CPDG: điểm 1/4
  CPDG: tìm bao
  CPDG: zoom
  CPDG: bo

  nó bị đứng
created: "2026-10-20"
updated: "2026-10-20"
scope: source-and-offline-only
native_acceptance: not-passed
source_change: safety-fix-plus-diagnostics
human_execution: completed-once-reported
next_probe: geometry-and-undo-acceptance-only
---

## Current Focus

hypothesis: "The latest actual user report says H566/CPDG eventually completed the whole run. The freeze cause and effect of Esc remain unproven; the entity-tail safety defect was demonstrated independently and fixed."
test: "Real Lisp helper regressions and headless tests pass. The user reports one completed native run; no independent geometry/role, timing, cancellation or UNDO verification was supplied."
expecting: "Preserve this completed-run report without promoting it to full native acceptance. No further source changes are needed for the commit request."
next_action: "Commit all current changes as explicitly requested; retain the current implementation. Geometry/role/UNDO acceptance remains manual, with no automatic host operation or approval."

## Symptoms and Latest Human Evidence

Expected: H566/CPDG completes four classified jobs, producing intended outlines or a failure report instead of appearing stuck.

Initial actual report: stops after CPDG: bo on point 1/4. The first instrumentation added point-check, primary-command-entry and primary-command-return markers.

The user then supplied this actual retest transcript:

```text
Command: H566
Nhấp đúp tên bên trái để đăng ký nét. Thêm quét kẻ các đường đang tick trong vùng vừa chọn.
Góc thứ nhất của vùng quét:
Góc còn lại:
CPDG: đọc nét mặt cắt
CPDG: đọc U
CPDG: điểm 1/4
CPDG: tìm bao
CPDG: zoom
CPDG: bo
CPDG: kiểm tra điểm bo
CPDG: gọi -BOUNDARY
CPDG: -BOUNDARY trả điều khiển
```

It proves the point check passed and the primary command call returned. It does NOT prove native command idle, a closed/correct outline, completed retagging or successful cleanup. No subsequent job/completion line, CMDACTIVE value, native prompt, elapsed duration, response to Esc or independent loaded-source identity was supplied. The earlier manager report over-localizing the stall inside the primary call is refuted and withdrawn. This retest is evidence, not acceptance or permission for this session to operate AutoCAD.

## Baseline and Constraints

- Repository D:/cty566/kcs-tool; branch v1.4; HEAD 46af01fdbc17e90ca0a6879c87d891aabb5bc85a.
- Preserve existing uncommitted Lề GC/Mặt đường classification/GUI changes and prior quick artifacts, STATE.md and other unrelated hunks.
- Preserve station ownership/radius, exact seeds, output roles, visibility, HPGAPTOL, view restoration and owned/idle/changed/confirmed-End UNDO safety.
- GSD debug continuation active; haiku, tdd_mode=false. The GSD resolver refreshed its sequential-dispatch sentinel; no worktree or branch was created, and no sentinel restore was performed.
- Source/offline only. No AutoCAD/GUI/CAD MCP/Civil 3D/COM, APPLOAD, DWG read/open/export/save, deployment, template change or host operation.
- No staging, commits, pushes, installs, automatic retries at a human gate or invented acceptance. Config commit_docs=true does not authorize a commit.
- Lisp keeps one UTF-8 BOM and CRLF-only newlines. Reuse scripts/check_kl_export.py and the existing bounded evaluator; no new dependencies/framework.

## Demonstrated Source Findings

### 1. Pre-existing subentities counted and retagged as new output

`entlast` identifies the last main entity. A heavy POLYLINE's existing VERTEX/SEQEND records, or an INSERT's ATTRIB/SEQEND, can still follow it in the entity chain. Starting the post-command walk directly at `(entnext (entlast))` can count those old records as new outlines and change their layer/color. A false positive count can also suppress the zero-output rollback.

Added `bc-tail-first` (autolisp/hoang_566.lsp:2339), skipping only leading VERTEX/SEQEND/ATTRIB. `bc-count`, CPDG retagging and BOCAT's shared `bc-retag` now start there. New main entities and their following subentities remain in the walk. The helper does not mutate geometry.

The real-helper regression uses tailpoly/VERTEX/VERTEX/SEQEND/new-LWPOLYLINE: old expressions count/retag 4 records; fixed expressions count/retag only the one new entity. A no-new-output case yields zero and no retags. This is a demonstrated data-safety/accounting fix, not proof of the user's freeze cause.

### 2. Cancellation and partial-output accounting

The primary boundary command arguments remain unchanged. One existing conditional Enter is retained; if still active, the undocumented `(command nil)` continuation is replaced by documented no-argument `(command)` (Esc). This is not a timeout or proof that the host cancels successfully.

Once the host is confirmed idle, a cancelled command's appended records are returned as a negative count. They are not counted as successful outlines or retagged. CPDG marks the run changed on a negative count, preserving owned-group rollback when no jobs succeeded even if both output layers already existed.

Parent verification caught an intermediate implementation trying to count records even when cancellation left CMDACTIVE nonzero. A new regression failed with `FAIL: entity walk while native command is active`. The final helper returns nil without counting/retagging when the host remains active, allowing the existing caller's hang exit; it does not keep sending speculative inputs.

If some other jobs succeeded, the existing policy keeps the whole group rather than individually deleting a cancelled job's leftovers. The negative-result branch now explicitly warns: `Bo đã hủy; còn N bản ghi mới. Kiểm tra/hoàn tác nhóm trước khi dùng số liệu.` This avoids silently treating a mixed run as verified data. No new deletion policy or blind U was introduced.

## Fine Diagnostic Markers

The existing three markers remain. After the primary return, cp-bo-try now records:

- `sau bo CMDACTIVE=N`;
- `gửi Enter kết thúc -BOUNDARY`, then `Enter trả điều khiển` if the conditional Enter returns;
- `hủy -BOUNDARY`, then `sau Esc CMDACTIVE=N` if cancellation returns;
- `lệnh bo còn hoạt động; dừng đọc entity` if still busy;
- `đếm phần bo đã hủy` before counting an idle cancelled command's leftovers;
- `đếm nét sau bo` before the normal count, then `đếm nét mới N` after counting;
- `gán layer xong` only after the positive-output retag walk returns.

The count marker precedes retagging; it is NOT a retag-completion marker. None of these lines validates output geometry or interrupts a native operation. The finer trace is necessary because the new human log only proves return from the primary call, not return from the following Enter, counting or retagging.

## Verification

All checks below are offline; command/geometry/host behavior is stubbed.

- Initial marker-order regression failed before instrumentation (`ValueError: substring not found`) and passed afterward.
- Real-helper tail regression plus in-memory old-expression mutations demonstrates 4 old-inclusive count/retags versus 1 new-only count/retag, for CPDG and the shared BOCAT retag path.
- No-new-output heavy-POLYLINE case: count 0, cp-bo-try 0, neither retag path edits anything.
- Successful cancellation with one appended object: one primary call, at most one Enter, one no-argument Esc; result -1 and no retag. Caller negative-change guard is checked in source.
- Failed cancellation remaining active: regression failed on the intermediate code, then passes with nil result and no entity traversal or retag.
- `uv run --no-sync python -X utf8 scripts/check_kl_export.py` PASS on the final source, including BOM/CRLF/balance checks and previous classification/view/CSV regressions.
- `uv run --no-sync ruff check scripts/check_kl_export.py` PASS.
- `uv run --no-sync ruff format --check scripts/check_kl_export.py` PASS; formatter left file unchanged.
- `git diff --check` PASS.
- Final `PYTHONUTF8=1 uv run --no-sync pytest -q --disable-warnings -m "not requires_excel and not requires_acad and not requires_tessdata"`: 602 passed, 9 deselected, 8 warnings in 28.18s, exit 0. Warning details were seen in the earlier continuation run: ZipFile cleanup on a closed file and openpyxl unsupported WMF. This Python suite does not test native bo.
- scripts/check_cpdg_boundary.py standalone stale-dialog assertions remain unresolved; it is imported as the bounded evaluator, not claimed standalone PASS.
- No native command, boundary timing, cancellation, UNDO restoration or AutoCAD UAT was performed by this session.

## Remaining Limits / Manual Checkpoint

- The freeze cause remains unproven. The primary call returned, but the following native Enter, cleanup, count, retag or later caller work can still be the blocking interval.
- bset still validates the point but is not passed into native -BOUNDARY. Effective native boundary set/viewport state is unknown. Do not restore unverified Advanced/Boundary Set/New tokens or change candidate geometry based on this trace alone.
- Finite Lisp loops do not bound native execution cost. No fake timeout, CMDECHO-cause claim or host-acceptance assertion was added.
- Source support: prior investigations are .planning/debug/cpdg-freeze-after-zone.md, .planning/debug/cpdg-boundary-invalid-point.md and .planning/quick/261020-r62-research-filtered-boundary-set-optimizat/261020-r62-RESEARCH.md.

Pending human action: manually load the updated D:/cty566/kcs-tool/autolisp/hoang_566.lsp and repeat the same window on a fresh DWG work copy, never saving over the source. H566/CPDG modifies that work copy; this is NOT a read-only probe. Record the last new CPDG marker, its CMDACTIVE line if available, and any native/F2 text if responsive. Do not send speculative Enter inputs. If the host cannot open F2, record that rather than infer a waiting prompt. No automatic host rerun or approval has occurred.

## Human Completion Report and Commit Authorization — 2026-10-20

After a trace containing `sau bo CMDACTIVE=0` and `đếm nét sau bo`, the user reported an apparent pause and said the count marker appeared after Esc. They then stated: `tự nhiên nó chạy được hết`.

This confirms one human-reported completed H566/CPDG run, not a proven freeze cause, reproducible performance fix, geometry/role accuracy or successful UNDO restoration. Keep the current code unchanged. The earlier request to reproduce the pause is no longer an unanswered execution checkpoint; only geometry/role/UNDO acceptance remains open. This session performed no host operation.

The user's subsequent `commit all` explicitly authorizes committing all current working-tree changes. It does not authorize pushing, releasing, or treating the remaining native acceptance as passed.

## Resolution

root_cause: "Freeze cause remains unproven. A later human run completed. Independently demonstrated source defects concern old subentities being counted/retagged as new and unsafe/incomplete cancellation accounting."
fix: "Shared leading-subentity skip for count and both retag paths; documented Esc continuation with partial-output accounting; idle guard before inspecting cancelled output; explicit leftover warning; fine post-return CMDACTIVE/phase markers. Geometry/classification/native primary arguments unchanged."
verification: "Final bounded checker, Ruff/format, diff hygiene and 602 headless tests pass (9 deselected, 8 warnings). The user reports one completed native run; geometry/roles, cancellation and UNDO acceptance remain pending. Commit explicitly requested by the user; no push."
