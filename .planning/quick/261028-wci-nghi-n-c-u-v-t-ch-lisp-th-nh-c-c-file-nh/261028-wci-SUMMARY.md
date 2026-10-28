---
phase: quick-261028-wci
plan: "01"
subsystem: autolisp
tags: [autolisp, refactor, loader, offline-checks]
requires: []
provides:
  - "Entry APPLOAD không đổi tự nạp 12 module theo một manifest"
  - "Bộ đọc nguồn offline dùng chung, dựa trên manifest"
  - "Kiểm tra bố cục/loader và chứng minh bảo toàn byte một lần"
affects:
  - autolisp/hoang_566.lsp
  - scripts/check_cpdg_boundary.py
  - scripts/check_kl_export.py
  - scripts/check_h566_activex.py
tech-stack:
  added: []
  patterns: [manifest-driven loading, offline host stubs, byte-preserving slices]
key-files:
  created:
    - autolisp/utils/core.lsp
    - autolisp/commands/trim.lsp
    - autolisp/commands/k98-side.lsp
    - autolisp/commands/bocat.lsp
    - autolisp/functions/registration.lsp
    - autolisp/screens/dialogs.lsp
    - autolisp/screens/quantities.lsp
    - autolisp/functions/geometry.lsp
    - autolisp/functions/sections.lsp
    - autolisp/functions/dap-sources.lsp
    - autolisp/functions/boundary-output.lsp
    - autolisp/README.md
  modified:
    - autolisp/hoang_566.lsp
    - autolisp/commands/csv-export.lsp
    - scripts/check_cpdg_boundary.py
    - scripts/check_kl_export.py
    - scripts/check_h566_activex.py
decisions:
  - "Giữ hoang_566.lsp làm entry APPLOAD; manifest literal *H566-MODULES* là nguồn thứ tự duy nhất cho cả load native và đọc offline."
  - "Tách đúng 12 khoảng liền mạch đã duyệt, không gộp file, không tạo thư mục rỗng, không đổi tên hàm hay hình học."
  - "Loader kiểm tra toàn bộ module trước khi nạp; lỗi nạp giữa chừng dừng lại và báo có thể còn định nghĩa cũ, không tuyên bố rollback."
metrics:
  duration: "một phiên thực thi offline"
  completed: "2026-10-29"
status: complete
actuals:
  tasks: 3
  commits: 4
  plan_head_before: 052d9ce76485acd3f7e0148e86a011936a53c03d
  plan_head_after: 2de54d1
---

# Quick 261028-wci: Tách AutoLISP thành 12 module

Tách cơ học `autolisp/hoang_566.lsp` thành 12 module liền mạch, giữ nguyên entry
APPLOAD và DCL; loader native tự xác định thư mục, kiểm tra trước mọi module và
nạp theo manifest. Toàn bộ bộ kiểm tra offline đọc lại chương trình qua đúng
manifest đó. Không thay đổi hàm, hình học, giao diện hay thứ tự side effect.

## Commit theo task

| Task | Nội dung | Commit |
|---|---|---|
| 1 | Loader + manifest một module + bộ đọc nguồn dùng chung | `a343a37` |
| 2 | Tách cơ học 12 khoảng liền mạch | `f199c8d` |
| 3 | Hoàn tất kiểm tra loader/bố cục, compare-ref, README | `ce96472` |
| Kiểm chứng cuối | Khai báo biến foreach của loader là local và thêm hồi quy chống ghi đè biến của caller | `2de54d1` |

## Bản đồ module cuối cùng

| Thứ tự | File | Dòng gốc (bao gồm) | Byte |
|---:|---|---:|---:|
| 1 | `autolisp/utils/core.lsp` | 1–149 | 7.003 |
| 2 | `autolisp/commands/trim.lsp` | 150–1807 | 57.949 |
| 3 | `autolisp/commands/k98-side.lsp` | 1808–2207 | 17.358 |
| 4 | `autolisp/commands/bocat.lsp` | 2208–2850 | 23.363 |
| 5 | `autolisp/functions/registration.lsp` | 2851–4050 | 52.994 |
| 6 | `autolisp/screens/dialogs.lsp` | 4051–5373 | 50.573 |
| 7 | `autolisp/screens/quantities.lsp` | 5374–6581 | 54.735 |
| 8 | `autolisp/functions/geometry.lsp` | 6582–7608 | 32.925 |
| 9 | `autolisp/functions/sections.lsp` | 7609–8915 | 56.145 |
| 10 | `autolisp/functions/dap-sources.lsp` | 8916–9396 | 23.226 |
| 11 | `autolisp/functions/boundary-output.lsp` | 9397–10273 | 46.957 |
| 12 | `autolisp/commands/csv-export.lsp` | 10274–11076 | 28.768 |

`autolisp/hoang_566.lsp` chỉ còn loader (7.921 byte) và manifest literal 12 dòng.
Không có bản sao toàn bộ nguồn thứ hai.

## Bảo toàn byte và form

- Nguồn gốc: 451.963 byte, một UTF-8 BOM, 11.076 dòng CRLF.
- 12 module: mỗi file đúng một BOM + CRLF; ghép sau khi bỏ đúng một BOM mỗi file
  được **451.960 byte**, đúng bằng thân nguồn gốc sau BOM.
- Chứng minh `--compare-ref 052d9ce7…`:
  - Blob Git của reference là **440.887 byte LF** (không phải CRLF).
  - So sánh chỉ chấp nhận đúng chuyển đổi checkout LF → CRLF: body module
    (451.960 byte CRLF) bằng reference chuyển LF→CRLF; và chuyển ngược CRLF→LF
    bằng đúng blob 440.887 byte.
  - **483** defun mức 0 duy nhất, đúng thứ tự; **10** lệnh `c:`; **14** form
    không phải defun mức 0, đúng thứ tự; không có thay đổi nào khác.
- 13 defun private `h566-loader-*` nằm riêng trong entry, không trùng tên và
  không thay thế defun gốc.
- `autolisp/hoang_566.dcl` không đổi (`git diff --exit-code` với reference = 0).
- DAP giữ nguyên danh tính nguồn, bộ lọc, Taluy/Đáy bắt buộc và hộp cố định
  `bc-union(out)` sau khi chèn nguồn; `case_dap_source_extent` vẫn chạy qua
  defun thật và pass.

## Kiểm tra bố cục/loader (offline)

`uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only`
pass với các nhóm sau:

- Manifest thật + thứ tự nạp đúng; thiếu module muộn → **0 lời gọi load**.
- Root: duy nhất từ lịch sử APPLOAD (Unicode/dấu cách/`\`), từ đường tìm kiếm,
  bỏ entry cũ không tồn tại; hai bản cài thật → từ chối và yêu cầu
  `*H566-LOAD-ROOT*`; override hợp lệ thắng, override sai không fallback.
- Lỗi nạp ở module sau dừng ngay, báo tên file + lỗi + khả năng còn định nghĩa
  cũ; `nil` từ `load` vẫn là thành công; nạp lại reset cờ, tính lại vị trí và
  nạp lại đủ module; guard `*H566-GUI-LOADED*` không bị đặt lại.
- Ca âm: thiếu module, trùng đường dẫn kiểu Windows, trùng defun mức 0, file
  Lisp không khai báo trong thư mục con, manifest tuyệt đối/`..`/sai đuôi,
  manifest tính toán/thiếu/trùng/rỗng/không phải chuỗi, module lệch ngoặc,
  chuỗi chưa đóng, thiếu/trùng BOM, byte không UTF-8, LF đơn, CR lẻ.

## Năm bộ hồi quy legacy (chạy riêng từng lệnh)

| Lệnh | Exit thực tế | Kết quả thực tế |
|---|---:|---|
| `scripts/check_cpdg_boundary.py` | 1 | `FAIL: the run label must be a local` (đúng baseline, dừng trước các check sau) |
| `scripts/check_kl_export.py` | 0 | PASS đầy đủ, gồm `case_dap_source_extent` |
| `scripts/check_low_line.py` | 0 | PASS |
| `scripts/check_h566_activex.py` | 1 | `AssertionError: native entity reader remains` (đúng baseline) |
| `scripts/check_h566_registration_perf.py` | 1 | `equivalence actual (1139, '4c01f4ece3005911c7c37523e092cc23be48aea6aee0968494699c85b57258e8'), expected 812` (đúng baseline) |

Không sửa, không bỏ qua, không đổi dữ liệu kỳ vọng để làm xanh ba lỗi có sẵn.
Mọi site đọc nguồn trong harness KL/ActiveX đều đã đi qua `load_lsp_text()`;
assertion của các bộ kiểm tra vẫn chạy như cũ.

## Sai khác / ghi chú

1. `git diff --check <reference> -- autolisp …` trả exit 2 với 7 cảnh báo
   `new blank line at EOF` tại `core`, `k98-side`, `bocat`, `registration`,
   `dialogs`, `quantities`, `dap-sources`. Đây là các dòng trống phân cách gốc
   nằm cuối đúng khoảng cắt đã duyệt; giữ lại để bảo toàn byte. Không có
   khoảng trắng lỗi nào khác và `git diff --check` trên working tree = 0.
2. Executor không commit các artifact GSD hay cập nhật STATE/ROADMAP. Orchestrator
   ghi nhận quick task trong STATE và commit PLAN/RESEARCH/SUMMARY/STATE riêng;
   ROADMAP không đổi.
3. Không có thay đổi dependency, lockfile, cấu hình host hay security.
4. Kiểm chứng cuối phát hiện bốn biến `foreach` chưa khai báo local trong loader.
   Thêm kiểm tra phạm vi biến trước khi sửa: FAIL tại `h566-loader-module-p` với
   `foreach variable part must be local`; sau khi thêm local `part`, `dir`,
   `module` vào bốn helper thì layout/loader/compare-ref đều PASS. Chỉ thay đổi
   khai báo của loader mới, không thay đổi byte/form của 12 module gốc.

## Trạng thái native (chờ người dùng, không chặn)

- APPLOAD entry ngoài Support paths, H566, nạp lại và ca DAP/UNDO trên bản sao
  bản vẽ: **CHƯA CHẠY**. Không có hành động AutoCAD/GUI/MCP/COM nào trong phiên
  này; toàn bộ kiểm tra loader là stub offline.
- Cần người dùng tự xác nhận trên AutoCAD thật; không tuyên bố native đã pass.

## Self-Check: PASSED

- Đủ 14 file nguồn/tài liệu mong đợi và script kiểm tra: FOUND.
- Bốn commit `a343a37`, `f199c8d`, `ce96472`, `2de54d1` đều là tổ tiên của HEAD: FOUND.
- Layout + compare-ref: exit 0; DCL diff với reference: exit 0.
- Năm lệnh legacy: khớp đúng baseline (2 PASS, 3 FAIL có sẵn).
