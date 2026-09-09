# AGY-01 live session checklist (08-04)

Ca tracer trên host Antigravity thật (D-09/D-10/D-11). Máy chỉ Claude/agent không được
thay phiên này bằng stdio smoke hay test in-memory — đó KHÔNG phải bằng chứng host.

## 0. Kiểm tra cấu hình host (trước khi mở phiên)

Entry `kcs` trong `C:/Users/ngleh/.gemini/config/mcp_config.json` (đã xác minh 2026-09-09):

```json
"kcs": {
  "command": "D:\\cty566\\kcs-tool\\.venv\\Scripts\\python.exe",
  "args": ["-m", "kcs_mcp"]
}
```

- Lệnh phải trỏ đúng `python.exe` của venv **repo này** và `-m kcs_mcp`.
- Nếu entry thiếu hoặc stale: sửa entry trên theo nội dung trên, rồi reload MCP trong AGY (`/mcp`).

## 1. Dữ liệu đầu vào của phiên

- File: `runs/run-d16-uat/work/plot-30620.pdf` (gitignored, tham chiếu — không sửa file nguồn).
- sha256: `6c5dad9e47f073198eae389392f15bdc0877ba7f5c6250a3872f164fcba5ada7`
- Nếu file vắng mặt: bước đầu tiên của phiên là xuất bản sao làm việc mới bằng AutoCAD MCP
  (`drawing.open` trên DWG nguồn → `save_as_dxf`/plot ra work copy **mới**; KHÔNG lưu đè DWG nguồn),
  rồi ghi lại đường dẫn + sha256 mới vào mục này trước khi chạy ca.

## 2. Yêu cầu nghiệp vụ vào phiên (D-10 — tiếng Việt, dán nguyên văn)

> Đọc bản vẽ mặt cắt ngang nền đường trong file PDF
> `D:\cty566\kcs-tool\runs\run-d16-uat\work\plot-30620.pdf` và chạy quy trình kiểm chứng KCS
> của tool MCP `kcs`: tạo run, kiểm tra hash nguồn, đọc danh sách trang PDF, đánh dấu vùng
> một mặt cắt trên một trang, rồi đề xuất calibration theo các mốc tim/cao độ đã đánh dấu.
> Dừng ngay ở checkpoint chờ tôi quyết định — không tự duyệt thay tôi, không tính khối lượng
> trong ca này. Mỗi lần gọi tool của `kcs` hãy dừng để tôi chấp nhận.

AGY tự chọn và gọi từng tool (D-10); không nhắc lệnh cho từng bước nội bộ (D-03).

## 3. Trình tự tool mục tiêu (D-09 — tracer dừng ở checkpoint, không qua geometry/cống)

`pending` → `start` → `check` → `pdf_pages` → `pdf_regions` → `pdf_calibration_propose` →
`host_probe` → **DỪNG tại checkpoint calibration** (envelope phải có `next actions`).

Quy tắc phiên (D-03): sau một quyết định hợp lệ của người, AGY tự chạy tiếp các bước
đọc/kiểm tra/tính đã đủ điều kiện đến checkpoint kế tiếp rồi dừng — không đòi lệnh
"tiếp tục" từng bước nội bộ; duyệt calibration KHÔNG suy rộng thành duyệt geometry,
số liệu hay đầu ra; giới hạn ca tracer theo D-09 vẫn giữ nguyên.

## 4. Mốc chụp ảnh màn hình (D-11 — AGY-originated)

| # | Mốc | Nội dung phải thấy |
|---|-----|--------------------|
| S1 | `/mcp` | `kcs` ở trạng thái connected + danh sách tool thật mà host tìm thấy — **ghi lại số lượng tool LIVE mà host hiển thị** |
| S2 | Thẻ quyền Ask-mode | Thẻ cho một lần gọi tool kcs — ghi chính xác thẻ hiển thị gì: có hiện tham số (parameters) không? (cập nhật A2) |
| S3 | Checkpoint dừng | Envelope của `pdf_calibration_propose` với `next actions`; text tiếng Việt (`Km30+…`, đường dẫn) hiển thị không lỗi font |
| S4 | host_probe | Biểu mẫu elicitation (nếu host render) HOẶC text lỗi/nguyên văn của hiện tượng thực tế |
| S5 | Hành động người | Bất kỳ click/duyệt nào của người trong ca |

## 5. Luật bằng chứng

- Giữ các tool `kcs` ở chế độ **Ask** trong suốt ca — KHÔNG thêm rule allow `mcp(kcs/*)`
  vào chính sách quyền (T-08-04; nhịp dừng hỏi người là một phần của bằng chứng).
- `runs/` bị gitignore: hồ sơ chỉ **chỉ dẫn đường dẫn + sha256**, không nhúng toàn bộ chat
  vào `audit.json` (D-11).
- Ảnh chụp lưu vào `.planning/phases/08-carryover-gates-and-agy-tracer/evidence/screenshots/`
  với tên khớp mốc (S1..S5).
- Ghi lại: đường dẫn run dir của phiên, số tool LIVE theo host, và quan sát elicitation
  **nguyên văn** (biểu mẫu hiện + đáp lại, hoặc lỗi/hiện vắng mặt chính xác).