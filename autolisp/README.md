# AutoLISP KCS Tool

`hoang_566.lsp` vẫn là điểm APPLOAD duy nhất. File này chỉ nạp các module
nguồn theo manifest `*H566-MODULES*`; toàn bộ hàm, lệnh và side effect gốc nằm
trong 12 module dưới đây. `hoang_566.dcl` phải nằm cạnh file entry.

## Bản đồ module (đúng thứ tự nạp)

| Thứ tự | File | Nội dung chính |
|---:|---|---|
| 1 | `utils/core.lsp` | Đọc entity/COM dùng chung, `vl-load-com` gốc |
| 2 | `commands/trim.lsp` | Nối nét thấp, demo, `c:DANHCAP` |
| 3 | `commands/k98-side.lsp` | Phụ trợ K98, `c:BIENK98` |
| 4 | `commands/bocat.lsp` | Hộp/gom nét, `c:BOCAT` |
| 5 | `functions/registration.lsp` | Đăng ký lý trình, `c:GIUAK98` |
| 6 | `screens/dialogs.lsp` | `gui-path`, hộp thoại, snapshot |
| 7 | `screens/quantities.lsp` | Tính KL, vòng hộp thoại `c:H566` |
| 8 | `functions/geometry.lsp` | Hình học, seed, biên, zoom |
| 9 | `functions/sections.lsp` | Mặt cắt/K98, `c:H566DONGTK` |
| 10 | `functions/dap-sources.lsp` | Gom nguồn DAP, job, audit |
| 11 | `functions/boundary-output.lsp` | Xuất kết quả, kiểm tra DAP, `c:CPDG/BOK98/BOLOPDAP` |
| 12 | `commands/csv-export.lsp` | CSV, `c:CPDGX`, `(gui-snap-once)` cuối file |

Byte của 12 module (sau khi bỏ đúng một BOM mỗi file) ghép lại đúng bằng thân
nguồn gốc trước khi tách. Không có bản sao toàn bộ nguồn nào khác.

## Ngữ nghĩa khi nạp

- AutoLISP phân giải lời gọi hàm tại thời điểm gọi, nên thứ tự module chỉ quan
  trọng với 14 form mức 0 (11 demo tự kiểm, `(vl-load-com)`, `(setq *cp-in-err* nil)`,
  `(gui-snap-once)`). Các biến toàn cục dùng chung giữ nguyên hành vi cũ.
- Loader kiểm tra **toàn bộ** đường dẫn module trước khi gọi `load` cho bất kỳ
  file nào. Thiếu một module thì không file nào được nạp.
- `load` trả `nil` không phải lỗi. Lỗi nạp thật sẽ dừng các module sau và đặt
  `*H566-LOAD-OK*` về `nil`; các defun/side effect của module đã nạp trước đó
  có thể còn trong phiên. Không có rollback giao dịch và không tự xóa lệnh cũ.
- Nạp lại sẽ tính lại thư mục, kiểm tra lại và nạp lại các module. Defun được
  định nghĩa lại (idempotent). Guard `*H566-GUI-LOADED*` của `gui-snap-once`
  không bị loader đặt lại.

## Triển khai và APPLOAD

1. Sao chép **toàn bộ** cây `autolisp/` (entry, 12 module và `hoang_566.dcl`).
2. APPLOAD đúng file `autolisp/hoang_566.lsp`. Không đổi tên entry.
3. Thư mục có thể chứa dấu cách và ký tự Unicode; AutoLISP phải đọc được UTF-8
   (file có BOM) để chuỗi tiếng Việt hiển thị đúng.

### Xác định thư mục nguồn

Loader thu thập các vị trí `hoang_566.lsp` hiện có từ đường tìm kiếm hỗ trợ và
lịch sử APPLOAD của profile/sản phẩm hiện tại, chuẩn hóa và khử trùng lặp theo
kiểu Windows. Nếu còn đúng một thư mục thì dùng thư mục đó. Nhiều bản cài khác
nhau sẽ bị **từ chối**, không tự chọn bản cũ.

Nếu không xác định được thư mục (ví dụ lịch sử APPLOAD chưa có entry, hoặc
APPLOAD bằng đường dẫn tuyệt đối ngoài Support paths), đặt biến toàn cục:

```lisp
(setq *H566-LOAD-ROOT* "D:/cty566/kcs-tool/autolisp")
```

rồi APPLOAD lại entry. Đây là biến người dùng tự đặt trong phiên; loader không
ghi lại vào registry hay cấu hình host. Việc AutoCAD ghi lịch sử APPLOAD ngay
khi nạp là giả định native, chưa được chứng minh offline.

## Bảo mật khi nạp

`load` các module nằm ngoài `TRUSTEDPATHS` có thể bị AutoCAD hỏi/chặn. Đây là
quyết định chính sách của người dùng trên máy thật. Loader **không** đổi
`SECURELOAD`, `TRUSTEDPATHS` hay bất kỳ đường tìm kiếm nào. Nếu cần, hãy tự
thêm thư mục `autolisp` (và các thư mục con chứa module) vào vị trí tin cậy
bằng giao diện AutoCAD; không tắt bảo vệ để chạy cho nhanh.

## Kiểm tra offline

Kiểm tra bố cục, manifest, loader (với host được stub) và các trường hợp lỗi:

```bash
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only
```

Một lần đối chiếu với Git reference (chỉ dùng khi cần chứng minh bảo toàn byte;
không phải fixture thường trực):

```bash
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py --layout-only \
  --compare-ref 052d9ce76485acd3f7e0148e86a011936a53c03d
```

Lưu ý newline: bản trong Git là LF, bản checkout trên Windows là CRLF. Phép
so sánh chỉ chấp nhận đúng chuyển đổi LF → CRLF của checkout; không chuẩn hóa
thêm bất kỳ byte nào khác.

Năm bộ hồi quy (chạy riêng từng lệnh, không nối chuỗi):

```bash
uv run --no-sync python -X utf8 scripts/check_cpdg_boundary.py
uv run --no-sync python -X utf8 scripts/check_kl_export.py
uv run --no-sync python -X utf8 scripts/check_low_line.py
uv run --no-sync python -X utf8 scripts/check_h566_activex.py
uv run --no-sync python -X utf8 scripts/check_h566_registration_perf.py
```

Kết quả baseline đã đo trên nguồn gốc, vẫn giữ nguyên sau khi tách:

| Lệnh | Exit | Ghi chú |
|---|---:|---|
| `check_kl_export.py` | 0 | PASS, gồm `case_dap_source_extent` |
| `check_low_line.py` | 0 | PASS |
| `check_cpdg_boundary.py` | 1 | FAIL có từ trước: “the run label must be a local” |
| `check_h566_activex.py` | 1 | FAIL có từ trước: “native entity reader remains” |
| `check_h566_registration_perf.py` | 1 | FAIL có từ trước: kỳ vọng digest/count cũ (812) so với thực tế (1139) |

Ba lỗi trên là baseline, không phải hồi quy do tách file; không sửa kỳ vọng
hay bỏ assertion để làm xanh.

## Kiểm tra native (còn chờ người dùng)

Chưa có bằng chứng chạy trong AutoCAD thật. Khi thuận tiện, trên bản sao bản vẽ
dùng một lần: APPLOAD entry bằng đường dẫn tuyệt đối ngoài Support paths, thử
`H566`, nạp lại, chạy ca DAP và UNDO, kiểm tra hộp thoại tiếng Việt và trạng
thái snapshot. Chỉ kết luận native đạt khi chính người dùng đã thực hiện và
xác nhận; các bộ kiểm tra Python ở trên chỉ là offline với host stub.
