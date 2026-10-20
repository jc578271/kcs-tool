---
status: awaiting_human_verify
trigger: "trong autolisp, hiện tại tôi đan tính KL bằng cách quét zone, nếu lấy (y: lý trình, x: dóng TK) làm tâm với bán kính input, thì xác định objects thuộc lý trình đó. nhưng tôi đang test không ra KL. kết quả sau khi quét zone: D:\\cty566\\kcs-tool\\templates\\that_khe\\cpdg\\TN_KM35_TKKTPD_10.csv"
created: "2026-10-20"
updated: "2026-10-20"
---

## Current Focus

hypothesis: Confirmed two separate source defects: areas could bind to unlabelled dongs, and LT used nearest bounding-box X rather than PLD's calibrated text/dong offset. The first revision was accepted by the user; the subsequent PLD-offset revision is now implemented and checked offline only.
test: Real LT/CPDGX/export defuns evaluated with a synthetic host: signed/zero offsets, TEXT/MTEXT alignment, sample registration/refusal, missing/deleted calibration, common radius/CSV centres, no-match refusal and prior area-assignment regressions.
expecting: The user manually loads the revised repository LSP, selects text and dong samples from the same section, reselects radius, scans a zone and checks a new CSV. No arbitrary nearest-dong fallback when offset qualification fails.
next_action: Await manual native retest of this offset revision; do not treat acceptance of the earlier assignment revision as acceptance of this one.

## Symptoms and Human Evidence

- Expected: centre X belongs to the TK dong matched by the signed offset from a text/dong sample pair, as in PLD; centre Y comes from the selected station text. A positive radius assigns KL outlines around that centre.
- Initial supplied _10.csv contained one Km35+0.00 / 35000.000 row and blank LDXKC/TC areas. Exact radius, sample geometry, registered layers and loaded LSP were not supplied.
- Failed retest supplied by the user:

```text
Command: H566
Gộp 4 dóng trùng X thành một mặt cắt.
Tính đã ghi 1 mặt cắt vào D:\cty566\kcs-tool\templates\that_khe\cpdg\TN_KM35_TKKTPD_11.csv, bỏ 3 dóng không có chữ, 0 chữ không đọc được lý trình, 0 chữ thừa trên một dóng, 0 REGION.
vẫn chưa được
```

- _11.csv had the same blank areas. The log establishes three unlabelled scanned dongs and zero counted REGION entities; it does not trace where every area landed or prove that the actual outlines are supported/closed.
- After the area-assignment revision, the user said "đã ok, lỗi do gì?". This is acceptance of that prior revision only.
- The user then clarified "dóng lý trình là dóng đã có khoảng cách đối với text lý trình (tương tự tab PLD), kiểm tra lại đã đúng chưa" and requested "sửa lại cho giống pld". Source inspection confirmed nearest-X matching still violated that requirement.

## Constraints

- GSD debug workflow active; checkout v1.4. No stage/commit/push or branch/worktree/remote changes.
- Preserve pre-existing BIENK98/GUI edits in autolisp/hoang_566.lsp, dirty DCL, .gsd/dispatch-isolation-sentinel.json and screenshots/2.png. Task changes are confined to LT/KL matching/assignment, directly affected callers/demos, offline checks and this artifact.
- Source drawings, CSVs and templates remain read-only. No assistant AutoCAD/Civil3D/COM/GUI/native Lisp/APPLOAD/DWG operation or deployment. Human retests never authorize assistant host access.
- No installs/sync, permission/config changes, external uploads, auto-closing of geometry or expansion of accepted geometry types.

## Source Evidence and Fix

### Earlier area-assignment revision

- Previously cpg-export could accept an area, bind it to ANY scanned dong, then emit rows only for labelled dongs. An accepted area on an unlabelled dong disappeared from CSV.
- Areas now bind only through parsed, labelled station lanes. With a positive radius, cpg-disk eligibility is authoritative at final assignment. Overlapping circles use cpg-tim-near in XY; sorted dong X breaks exact distance ties.
- Without a positive radius, cpg-bind receives labelled lanes only. Its section-cell logic is unchanged.
- The old OR window/ownership/horizontal tests remain an admission prefilter. cpg-disk tests bounding-box/circle INTERSECTION, not full containment or exact curve/circle intersection.

### PLD-offset revision

- LT now retains actual sample entities in *LT-TEXT-SAMPLE* and *LT-DONG-SAMPLE*, not just their layers. Cancellation or a refused sample keeps the existing registration.
- cpg-offset measures signed dongX - textX. Zero is valid. Missing/deleted samples stop radius registration or Tính before zone/file prompts; old layer-only registrations must be reselected.
- Reuse kg-text-x: justified TEXT reads DXF 11; left TEXT and MTEXT read DXF 10. Label bounding-box width no longer controls reference X. Text Y remains the existing bounding-box-centre convention.
- cpg-dong-x reuses tb-segs, kg-chain, kg-low-end and kg-chain-x, with the same open, straight-chain and nonzero-end restrictions as PLD. It does not use dong bounding-box X.
- cpg-dong applies unchanged kg-keep qualification/tolerance, then chooses nearest to textX + offset only among qualified candidates. No match returns nil, not an arbitrary nearest dong.
- Offset is passed through LT radius construction, LT export, shared centre/row selection, global admission anchors and c:CPDGX. CPDGX measures its own pair and retains its default KL layers without mutating LT registrations.
- Radius and export now share cpg-cens, producing one centre per matched dong and using cpg-cen's offset-adjusted text choice. This also fixes a reproduced discrepancy where radius selected an extra label's Y but CSV selected the primary label.
- All cpg-export/cpg-cen/cpg-cens callers and the disk demo were updated for their new arities. New variables are local except the two intentional LT sample globals.
- No changes to PLD command/helper bodies, native area extraction, unit conversion, rounding or CSV columns. Open/unsupported outlines remain excluded; REGION/HATCH/INSERT are not newly accepted.

## Verification

- Earlier baseline replay of HEAD export/helper bodies in memory: EXPECTED RED, ['Km35+100.00', '35100.000', '']; previous assignment revision then passed.
- Before offset wiring, positive-offset regression: EXPECTED RED, (20.0, ['Km35+0.00', '35000.000', '']).
- New radius-vs-CSV duplicate-label regression: EXPECTED RED, radius 4.0 instead of 204.0; passed after both paths shared canonical centres.
- `uv run --no-sync python -X utf8 scripts/check_kl_export.py` -> PASS on the latest revision. Covers positive/negative/zero offsets through sample registration, radius and export; left/justified TEXT and MTEXT; chain endpoint X independent of bbox; degenerate/curved/closed dong rejection; cancelled/invalid samples; missing/deleted calibration; no-match refusal; CPDGX offset arguments and actual export; duplicate/cross-dong labels; unlabelled dongs; circle overlaps/XY ties; unsupported/open outline rejection; no-radius fallback; missing KL guard; actual disk demo.
- Loader verifies whole-source parenthesis balance, exactly one UTF-8 BOM and CRLF-only LSP.
- `uv run --no-sync ruff check scripts/check_kl_export.py scripts/check_cpdg_boundary.py` -> PASS.
- `uv run --no-sync ruff format --check scripts/check_kl_export.py` -> PASS.
- Scoped `git diff --check` -> PASS.
- In-memory comparison against HEAD -> PASS: c:GIUAK98, kg-text-x, kg-chain, kg-chain-x, kg-low-end, kg-sep, kg-keep, tb-segs, tb-lwverts and tb-heavyverts are unchanged.
- Existing `scripts/check_cpdg_boundary.py` still FAILS at `missing defuns: cp-gui-seed, cp-gui-rows`. This unrelated stale GUI expectation was not repaired. Its directly affected sample-pick assertions/helper arities were updated, but the checker stops before reaching them; the independent KL check executes the changed paths.
- The evaluator is bounded and synthetic; cpg-sects is stubbed nil, COM/selection/area values are host fakes. These results do NOT verify native compilation, actual DWG geometry, heavy-polyline host traversal, section-cell geometry, COM failures or performance.
- No native UAT or user acceptance of this newest offset revision yet. No drawing was opened, edited, exported or saved by the assistant.

## Resolution

root_cause: Source-level loss of areas bound to unlabelled dongs, followed by a separately confirmed mismatch between nearest-bbox-X matching and the required PLD sample-pair offset contract.
fix: Labelled-station radius assignment plus sample-pair signed-offset qualification, alignment-based reference X, shared radius/CSV centre choice and all production caller updates.
verification: Latest offline checks above pass, except the explicitly documented pre-existing CPDG checker failure. Await manual native retest of the PLD-offset revision.
files_changed:
  - autolisp/hoang_566.lsp
  - scripts/check_kl_export.py
  - scripts/check_cpdg_boundary.py (bounded while support and directly affected sample/offset checks)
  - .planning/debug/h566-kl-radius-no-objects.md
