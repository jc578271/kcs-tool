---
phase: quick-261027-gej
plan: "01"
status: complete
subsystem: autolisp-gui
tags: [autolisp, dcl, boundary, gui, offline-regression]
requirements: [QUICK-261027-GEJ]
key-files:
  created: []
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/hoang_566.dcl
    - scripts/check_kl_export.py
decisions:
  - "DAP reuses the Bo K98 worker (cp-bo-run) with kind DAP instead of a parallel lifecycle"
  - "Seed is the actual bottom-chain midpoint interpolated at mid-X, lowered by a typed positive offset (Enter = 0.01), not bbox centre or half length"
  - "One result layer 566_LOPDAP in ACI 3; no U/LDXKC/TC classification for Taluy"
  - "Offset is asked once per run before any job, UNDO group or layer creation"
  - "566_LOPDAP excluded from cp-wall-drop in every mode; not added to cp-output-layer-p"
metrics:
  tasks: 2
  files_changed: 3
  lines: "352 insertions, 53 deletions (source files only)"
commits: none
---

# Quick 261027-gej: bo lớp đắp button summary

## One-liner

Nút "bo lớp đắp" dùng layer Taluy riêng, seed tại trung điểm chuỗi đáy thực dịch xuống d (mặc định 0.01, nhập mỗi lần chạy), tạo một đường BOUNDARY native trên layer xanh 566_LOPDAP (ACI 3), tái dùng nguyên worker Bo K98.

## Changed regions

### `autolisp/hoang_566.dcl` (+21)

- `kcs_gui`: thêm row `Taluy` với `list_box key = "f_taluy"` (width 8, height 2, fixed, single-select) ngay sau row K98.
- `kcs_gui`: thêm button `key = "op_bolopdap"; label = "bo lớp đắp";` giữa `op_bok98` và `op_cpdg`.

### `autolisp/hoang_566.lsp` (163 dòng đổi)

- `cp-mat-aci`: `( (member layer '("566_LOPDAP")) 3 )` — xanh lá ACI 3; ACI 4/6/7 cũ giữ nguyên.
- `gui-common-keys` / `gui-multi-keys`: thêm `"Taluy"` để dùng nguyên luồng thêm/xóa layer, snapshot và "Xóa tất cả".
- `gui-actions`: thêm `(action_tile "f_taluy" "(gui-request \"pld\" \"Taluy\" \"layers\")")` và `(action_tile "op_bolopdap" "(gui-request \"pld\" \"bolopdap\" \"op\")")`.
- `gui-fill`: thêm `(gui-lay-count-fill "f_taluy" "Taluy")`.
- `gui-op`: whitelist thêm `"bolopdap"`; dispatch thêm `( (= key "bolopdap") (c:BOLOPDAP) )` trước nhánh `( T (c:CPDG) )`.
- `cp-wall-drop`: `"566_LOPDAP"` vào danh sách layer loại khỏi tập tường cho mọi mode.
- `cp-k98-bot`: nhận thêm tham số `off`; seed `(list xm (+ yy (if (numberp off) off 0.01)) 0.0)`. Thuật toán `kb-floors`/nội suy tại `xm` không đổi; K98 truyền `0.01`.
- `cp-k98-bot-jobs`: truyền `0.01`.
- Mới `cp-dap-items`: giữ nguồn trên layer Taluy đã chọn, `LINE`/`LWPOLYLINE`/`POLYLINE` mở, `cp-source-visible-p`, `tb-segs` đọc được; không lọc chữ U.
- Mới `cp-dap-jobs`: `cp-k98-buckets` cho đúng lý trình/sở hữu, một job `("566_LOPDAP" seed record owner)` mỗi nguồn; thiếu đáy → `*CP-K98-WHY* = "thieu-day-dap"`. Biến lặp `it` cục bộ, không ghi đè trạng thái caller; checker khóa bất biến này.
- Mới `cp-dap-taken`: `cp-out-at` với `1e-6` trên kết quả DAP cùng không gian/owner.
- Mới `cp-dap-off`: `initget 6` + `getreal` prompt `"Độ dịch xuống của điểm bo (Enter = 0.01): "`; Enter → 0.01, Esc → nil, giá trị không dương/không hữu hạn → nil qua `h566-radius-p`.
- `cp-bo-run`: `kind` nhận thêm `"DAP"`; `outlays` thành `cond` (K98 hai layer, DAP một `566_LOPDAP`, còn lại CPDG hai layer); chọn layer theo Taluy khi GUI/command DAP; hỏi offset một lần trước job/UNDO/layer; truyền `(- 0.0 dapoff)`; bucketing `(member kind '("K98" "DAP"))`; taken test chọn `cp-dap-taken`; tạo layer bằng `vl-some` cho N layer; thông báo cuối dùng `cp-gui-join outlays`; thông báo từ chối riêng cho DAP.
- Wrapper mới `(defun c:BOLOPDAP () (cp-bo-run "DAP"))`.

### `scripts/check_kl_export.py` (+221)

- Thêm helper vào `HELPERS`/`global_defun`: `cp-dap-off`, `cp-dap-items`, `cp-dap-jobs`, `cp-dap-taken`.
- Fixture `bo_host` thêm `"Taluy"`/`"TALUY"`; các call trực tiếp `cp-k98-bot` thêm `0.01`.
- Mới `case_bo_lopdap()` gọi từ `main()`: seed mặc định `[15.0,-20.01,0.0]`, `initget 6`, prompt "dịch xuống", layer/ACI 3/không 420, offset 0.025, đảo đỉnh, đáy dốc (`[15.0,-19.98,0.0]`), offset 0/âm/NaN/Esc không tạo gì, thiếu Taluy, đáy phẳng (`thieu-day-dap`), nguồn ngoài vòng tròn, kết quả DAP cũ cùng không gian bị bỏ qua, kết quả ở `Layout2` không bị bỏ qua, layer kết quả khóa, `h566-retag` xóa TrueColor, wrapper và dispatcher `gui-op("bolopdap")` thật.
- Assertion DCL/snapshot cập nhật theo `f_taluy` + `op_bolopdap` (số khóa `*gui-lay*` 6 → 7). Thêm LINE Taluy dốc với seed `[15.0, -19.51, 0.0]`; ca nguồn không có đáy là LINE thẳng đứng, không phải đường ngang.

## Verification

| Lệnh | Kết quả |
|---|---|
| `uv run --no-sync python -X utf8 scripts/check_kl_export.py` | exit 0; PASS cho toàn bộ case cũ + PASS "bo lớp đắp ... leaves sources, CPDG, K98 and BOCAT behaviour unchanged"; in OFFLINE ONLY |
| `uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py` | exit 0; các PASS hiện có, kể cả structural startup test |
| `git diff --check` | không output (sạch) |
| `git status --short` | 3 tệp nguồn + STATE.md + thư mục quick chưa track; sentinel chỉ bị đổi timestamp bởi khởi tạo GSD và đã được điều phối viên khôi phục về đầu phiên |

BOM UTF-8 đơn và CRLF được giữ: LSP BOM=1, LF=CRLF=10353; DCL BOM=1, LF=CRLF=379.

## Deviations from plan

- Khi tạo layer, plan nói "chuyển phần tạo layer sang duyệt/join danh sách". Dùng một `vl-some` thay vì `mapcar` để giữ đúng số form `progn` mà structural test của `check_cpdg_boundary.py` nhận theo hình dạng — không đổi hành vi.
- `(- 0.0 dapoff)` thay vì `(- dapoff)` vì evaluator offline trong checker trả nguyên giá trị cho phép trừ một ngôi; trong Lisp thật cả hai tương đương.

## NOT RUN (native, chưa nghiệm thu)

Không mở AutoCAD, không đọc/lưu DWG, không APPLOAD, không điều khiển GUI. Các mục sau **chưa được kiểm tra** và không được coi là PASS:

- BOUNDARY native thực sự tạo đường bao tại điểm dưới Taluy với d=0.01 và d khác.
- Màu xanh lá hiển thị thực tế và việc ghi đè TrueColor trên entity mới.
- Phạm vi nhiều lý trình, bất biến nguồn trên bản vẽ thật, Esc an toàn và một nhóm UNDO.

## Commits

Không stage, không commit, không push, không đổi nhánh theo chỉ đạo thực thi. Điều phối viên xử lý hồ sơ GSD.
