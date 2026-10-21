---
phase: quick-261021-ucw
plan: "01"
status: complete
host_uat: human_needed
subsystem: autolisp
tags: [autolisp, hoang_566, low-line, junction, offline-checker]
key-files:
  created:
    - scripts/check_low_line.py
  modified:
    - autolisp/hoang_566.lsp
commits:
  - "77ed46e feat(261021-ucw): choose low-line junction by reverse-ray CCW sweep"
  - "70e45cf test(261021-ucw): pin low-line traversal angles, demos and edge shapes"
  - "c8a7c72 fix(261021-ucw): normalize reverse rays before junction sweeps"
plan_head_before: "67a8002d4d58b388c603e1df4b84ca72d67c14a7"
plan_head_after: "c8a7c72"
metrics:
  tasks: 2
  files: 2
  commits: 3
---

# Quick 261021-ucw: Nối nét thấp chọn nhánh theo CCW từ tia ngược hướng đi tới

## One-liner

`tb-best` giờ nhận vector hướng đi thực tế và chọn nhánh có góc quét CCW nhỏ nhất
tính từ tia ngược (incoming + π); `tb-walk` truyền vector `ph -> pt` của cạnh vừa
đi, khởi tạo +X cho mỗi component. Kiểm chứng offline bằng defun thật qua
evaluator hiện có: RED kết thúc ở `(-1,1)`, GREEN kết thúc ở `(-1,3)`.

## Kết quả

- Quy tắc mới: tại ngã ba, quét ngược chiều kim đồng hồ từ tia **ngược hướng
  đi tới thực tế** (heading + π) và lấy nhánh hợp lệ đầu tiên. Cách diễn đạt
  "tia xuôi" cũ đã bị thay thế.
- Giữ nguyên: `tb-start` (đầu trái / trái nhất), bộ lọc "còn nhánh sang phải"
  (`dx > 1e-4` / `dx < -1e-4`), nhánh dọc và nhánh chỉ-qua-trái, `skip`/`seen`,
  tách đồ thị, tolerance, gộp ID nguồn, hình dạng kết quả
  `((point-list source-id-list) ...)`.
- Không thay đổi: chọn entity, tạo output, layer/màu, UNDO, xử lý lỗi, GUI/DCL,
  persistence, nguồn DWG. Không thao tác host, không đọc/ghi DWG.
- `tb-low-p` (so sánh "thấp hơn" cũ) chỉ còn là tie-break khi góc quét bằng nhau.

## Caller search (trước khi sửa)

- `tb-best`: chỉ `tb-walk` gọi (production). `tb-walk`: chỉ `tb-low-paths` gọi.
- `tb-low-paths`: `c:DANHCAP` (dòng ~1522) và `tb-low-demo` + lời gọi có guard
  lúc load. Không có caller nào khác trong `autolisp/`, `scripts/`, `tests/`.
- `tb-low-p`/`tb-probe`: chỉ phục vụ `tb-best`; `gui-op("danhcap")` và
  `c:DANHCAP` trực tiếp cùng đi vào lõi này.
- `scripts/check_kl_export.py` không kiểm hình học định tuyến (nó thay
  `tb-low-paths` bằng nil ở test persistence DANHCAP) — không sửa test đó.

## Thay đổi mã

`autolisp/hoang_566.lsp`

- `tb-best (cands dir tol ...)`: tính trực tiếp tia ngược bằng
  `back = angle(dir, (0,0))`, tương đương heading + π đã chuẩn hóa vào `[0,2π)`;
  với mỗi ứng viên `sweep = angle((0,0),pt-ph) - back`, chuẩn hoá một lần
  cộng/trừ `2π`; chọn `sweep` nhỏ nhất; bằng nhau thì `tb-low-p`.
  Bộ lọc phải/trái giữ nguyên.
- `tb-walk`: thêm biến `dir`, khởi tạo `(1.0 0.0)` cho mỗi component; sau khi
  chọn cạnh, `dir = pt - ph` (vector thực tế của cạnh vừa đi).
- Cập nhật comment cũ không còn đúng: header file, `tb-best`, `tb-low-paths`,
  comment fuzz trong `c:DANHCAP`. Comment nguồn/UNDO và giải thích tie-break
  `tb-low-p` được giữ.

`scripts/check_low_line.py` (mới, stdlib, không dependency)

- Import `check_kl_export` để dùng `load_source`, `drawing_host(Drawing())`,
  `ev.read_form/invoke`; nạp closure defun low-line thật từ nguồn.
- Chỉ thêm 2 native primitive cục bộ trong checker (không sửa evaluator dùng
  chung): `last` (phần tử cuối) và `angle` (heading XY bằng `math.atan2`, chuẩn
  hoá `[0, 2π)`).
- Không có graph walker/selector Python; toàn bộ định tuyến chạy trong Lisp.

## RED/GREEN (defun thật, offline)

RED — trước khi sửa Lisp, checker đầy đủ chạy trên nguồn cũ:

```
$ uv run --no-sync python -X utf8 scripts/check_low_line.py
FAIL: [[-4.0, 0.0, 0.0], [-4.0, 4.0, 0.0], [2.0, 4.0, 0.0], [2.0, 2.0, 0.0], [0.0, 2.0, 0.0], [-1.0, 1.0, 0.0]]
EXIT=1
```

Đúng lỗi cần bắt: tới ngã ba đi về hướng tây nhưng chọn nhánh dưới `(-1,1)`
(luật "thấp hơn" cũ), không phải lỗi primitive của evaluator.

GREEN — sau khi sửa:

```
$ uv run --no-sync python -X utf8 scripts/check_low_line.py
PASS: real low-line defuns: reverse-ray CCW junction choice on west/east/south/oblique arrivals and wraparound, deterministic equal-angle tie, all six tb-low-demo cases, permutation/reversal invariance, and empty/degenerate/split/tolerance/loop/reset shapes
OFFLINE ONLY: bounded helper evaluation with a local angle/last stub; AutoCAD was not run and no drawing or DWG was read. Host UAT pending.
EXIT=0
```

Các assert chính:

- Tây-arrival: `path[0]=(-4,0)`, `path[-1]=(-1,3)`; ids có `upper`, không có
  `lower`.
- Đông-arrival (xuống / thẳng-phải / lên): chọn `down` `(3,-1)`, loại
  `straight` `(4,0)` và `up` `(3,1)`.
- Góc trực tiếp: incoming NW `(-1,1)` → chọn east thay vì south; wrap 170°/185°
  chọn 185° (không để sweep âm thắng); tie cùng góc chọn theo `tb-low-p` (k nhỏ).
- `tb-low-demo` thật: không note nào chứa "failed" (đủ 6 ví dụ cũ).
- Hoán vị item và đảo chiều point-list cho cùng path; input rỗng/zero-length;
  tách 2 nhóm; gap 0.03 nối / 0.2 tách; loop tam giác kết thúc đúng hình dạng;
  component thứ hai khởi tạo lại +X (nếu rò hướng nam từ component trước sẽ
  chọn nhánh bắc).

### Kiểm tra bổ sung hướng đi xuống — RED/GREEN

Orchestrator bổ sung ca thật `(-2,2) -> (0,2) -> (0,0)` với hai nhánh
xuống `(0,-1)` và phải `(1,0)`. Tại `70e45cf`, checker FAIL:

```
FAIL: ('south arrival', [[-2.0, 2.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
```

Nguyên nhân: `heading + π` có thể lớn hơn `2π`, nên cộng `2π` một lần
vẫn để sweep âm. Commit `c8a7c72` dùng trực tiếp `angle(dir, (0,0))` để
chuẩn hóa tia ngược trước phép trừ. GREEN: đường trên kết thúc ở `(0,-1)`,
ID có `south` không có `east`; incoming SW chọn north thay vì east, incoming
south giữ ứng viên north với sweep bằng 0. Hai checker và diff-check được
orchestrator chạy lại PASS sau sửa. So sánh hoán vị tái dùng tolerance
`same`, không dùng builtin `round`.

## Lệnh kiểm chứng và kết quả

```
uv run --no-sync python -X utf8 scripts/check_low_line.py      -> PASS (exit 0)
uv run --no-sync python -X utf8 scripts/check_kl_export.py     -> PASS (exit 0)
git diff --check 67a8002 -- autolisp/hoang_566.lsp scripts/check_low_line.py
                                                               -> không lỗi (exit 0)
```

Bảo toàn byte Lisp: BOM UTF-8 có đúng 1, LF 7132 = CRLF 7132 (checker
`load_source` cũng assert hai điều kiện này).

## Baseline đã biết (không sửa, không che)

```
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
FAIL: missing defuns: cp-gui-seed, cp-gui-rows   (exit 1)
```

Đây là FAIL có từ trước, ngoài phạm vi thay đổi hẹp này. Không sửa, không đánh
dấu pass, không suppress.

## Deviations / giới hạn

- Không có checkpoint, không có thao tác host, không cài dependency.
- Theo chỉ đạo của orchestrator: **không** sửa `.planning/STATE.md`, không commit
  PLAN/SUMMARY/STATE; STATE và bảng quick do orchestrator cập nhật.
- Commit tách theo task: `77ed46e` (Lisp + tracer checker), `70e45cf` (mở rộng
  checker cho edge case Task 2), `c8a7c72` (sửa chuẩn hóa tia ngược và pin hồi quy
  bổ sung hướng đi xuống do orchestrator phát hiện khi kiểm chứng).
- Giới hạn evaluator có chủ đích: đây là bounded evaluator, không phải AutoLISP
  native; không chứng minh hình học/BOUNDARY/UNDO/GUI trên AutoCAD thật.

## Cập nhật STATE (orchestrator thực hiện)

- Đã thêm hàng quick bằng `quick-tasks-append`, trỏ commit `c8a7c72`, và cập nhật
  `last_activity_desc`/`Last activity`: 2026-10-21 — Quick 261021-ucw: nối nét thấp
  chọn nhánh CCW từ tia ngược hướng đi tới; sửa wrap góc; checker low-line và KL
  PASS offline; CPDG checker FAIL sẵn; đã commit, chưa UAT AutoCAD, không push.
- `stopped_at` giữ nguyên trạng thái phiên trước; không đổi milestone/blocker.
- Lưu ý: `check_cpdg_boundary.py` vẫn FAIL sẵn (thiếu `cp-gui-seed`,
  `cp-gui-rows`), không liên quan thay đổi này.

## Host UAT — human_needed (chưa thực hiện, không được auto-approve)

Chỉ sau khi người dùng phê duyệt rõ ràng và tự mở một bản vẽ/bản sao dùng một
lần: APPLOAD Lisp, chạy `DANHCAP` và H566 "Nối nét thấp"; kiểm ngã ba tới từ
hướng đông, chéo và tây theo luật quét CCW từ tia ngược; xác nhận entity gốc
còn nguyên, output mới đúng quy ước layer H566_, một lần `U` hoàn tác nhóm vừa
tạo. Không lưu đè file nguồn. Phiên này không thực hiện và không ghi nhận UAT
này là đã đạt.

## Self-Check: PASSED

- `scripts/check_low_line.py` tồn tại; `autolisp/hoang_566.lsp` tồn tại.
- Commit `77ed46e`, `70e45cf` và `c8a7c72` đều là ancestor của HEAD.
- Sentinel orchestration chỉ thay timestamp do chính tác vụ này tạo; đã khôi phục
  về trạng thái ban đầu sau khi executor kết thúc. Các artifact quick và STATE
  được orchestrator đưa vào commit tài liệu cuối, tách khỏi commit mã.
