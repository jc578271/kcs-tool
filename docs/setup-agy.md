# Cài đặt `kcs-tool` và bộ MCP trên máy mới với Antigravity (`agy`)

Hướng dẫn dùng chung cho bất kỳ máy nào đã clone repo `kcs-tool` để chạy với Antigravity CLI (`agy`) hoặc Antigravity IDE, bao gồm cài đặt `kcs` MCP và 3 MCP ngoài thường dùng (`autocad-mcp`, `excel-mcp`, `word-mcp`).

Các chỗ thế đường dẫn dùng trong hướng dẫn:
- `<REPO_ROOT>`: thư mục gốc repo `kcs-tool` trên máy hiện tại.
- `<PROJECTS_ROOT>`: thư mục cha chứa các repo MCP cùng cấp (ví dụ `D:\projects`).

## 1. Yêu cầu môi trường

- **Hệ điều hành:** Windows (bắt buộc nếu xuất hồ sơ KCS `.xlsm` / PDF qua Excel COM hoặc chạy `autocad-mcp` chế độ COM live với AutoCAD).
- **Công cụ nền:**
  - `git`
  - `uv` (quản lý `.venv` theo `uv.lock`)
  - Python `>=3.11,<3.14` (cả `kcs-tool` lẫn `autocad-mcp`, `excel-mcp`, `word-mcp` đều chạy tốt trên Python 3.11–3.13; nếu máy chưa có, chạy `uv python install 3.12`)
  - Antigravity CLI (`agy`) đã cài và đăng nhập (hoặc Antigravity IDE)
- **Tùy chọn theo công việc:**
  - **Microsoft Excel** (bản desktop cài local): cần cho bước điền/tính lại/xuất PDF hồ sơ KCS `.xlsm`.
  - **Autodesk AutoCAD** (ví dụ AutoCAD 2025): cần nếu chạy `autocad-mcp` ở chế độ COM live (`AUTOCAD_MCP_BACKEND=com`); nếu chỉ đọc/ghi DXF headless thì không cần mở AutoCAD.
  - **Microsoft Word** (bản desktop cài local): cần nếu dùng chức năng `convert_to_pdf` trong `word-mcp`.
  - **NVIDIA CUDA GPU**: nhóm mặc định `gpu` trong `pyproject.toml` dùng cho OCR nhanh (chấm chuyến `kcs cham`). Máy không có GPU NVIDIA dùng nhóm `cpu`.
  - **MCP ngoài (cài độc lập):** `autocad-mcp`, `excel-mcp`, `word-mcp` chạy tách biệt với `kcs`, không lồng vào `kcs_mcp`.

## 2. Cài môi trường Python cho `kcs-tool` (`.venv`)

Mở PowerShell tại `<REPO_ROOT>` và chọn 1 trong 2 lệnh phù hợp với phần cứng máy:

- **Máy có GPU NVIDIA (mặc định):**

```powershell
uv sync
```

- **Máy chỉ có CPU (không dùng CUDA):**

```powershell
uv sync --no-default-groups --group cpu
```

- Nếu cần chạy bộ kiểm thử/lint (`pytest`, `ruff`), thêm `--extra dev` (ví dụ `uv sync --extra dev` hoặc `uv sync --no-default-groups --group cpu --extra dev`).

### Kiểm tra nhanh sau khi sync

1. Kiểm tra CLI:

```text
uv run kcs --help
uv run kcs parse-station "Km1+250.50"
```

2. Kiểm tra `kcs` MCP server cục bộ qua stdio (trước khi gắn vào AGY):

```powershell
.venv\Scripts\python.exe scripts\mcp_stdio_smoke.py
```

Kết quả đạt khi lệnh in ra 1 dòng JSON có `"server_info": {"name": "kcs", ...}` và `"tool_count"` lớn hơn 0.

## 3. Cài các MCP ngoài (`autocad-mcp`, `excel-mcp`, `word-mcp`)

Các MCP này là repo độc lập; nên clone cùng cấp dưới `<PROJECTS_ROOT>` để đường dẫn gọn và dễ nâng cấp. Chỉ cần cài những MCP phục vụ công việc của máy.

### 3.1. `autocad-mcp` (AutoCAD MCP Pro — COM + ezdxf)

Repo: `https://github.com/U-C4N/Autocad-MCP` (yêu cầu Python `>=3.11`).

```powershell
cd <PROJECTS_ROOT>
git clone https://github.com/U-C4N/Autocad-MCP.git autocad-mcp
cd autocad-mcp
uv sync --no-dev --extra full
```

- Extra `full` cài đủ `pywin32` (Windows COM), `Pillow` (chụp ảnh màn hình/render), `matplotlib` (xuất PDF headless) và `openpyxl` (xuất bảng thống kê).
- Khi cấu hình trong `mcp_config.json`, kiểm tra lại `CAD_PROGID` và `ACCORECONSOLE_PATH` đúng theo đời AutoCAD cài trên máy (ví dụ AutoCAD 2025 dùng `AutoCAD.Application.25`; nếu không chạy COM có thể đổi `AUTOCAD_MCP_BACKEND` sang `ezdxf`).
- Nên giữ `CAD_LAUNCH=never` (chỉ gắn vào AutoCAD người dùng đã mở, không tự mở nền) và `DISCOVERY_MODE=search` (chỉ lộ 6 tool gốc ra `tools/list`, còn toàn bộ ~257 tool được tìm và gọi qua `search_tools` / `describe_tool` / `call_tool` để tiết kiệm token).
- Nguyên tắc an toàn: luôn mở DWG nguồn ở chế độ chỉ đọc và lưu/xuất ra bản copy mới; không `QSAVE` đè file DWG gốc.

### 3.2. `excel-mcp` (`haris-musa/excel-mcp-server`)

Repo: `https://github.com/haris-musa/excel-mcp-server` (bản `>=2.3`, yêu cầu Python `>=3.11`).

```powershell
cd <PROJECTS_ROOT>
git clone https://github.com/haris-musa/excel-mcp-server.git excel-mcp-server
cd excel-mcp-server
uv sync --no-dev
```

Kiểm tra nhanh sau khi cài:

```powershell
.venv\Scripts\python.exe -m excel_mcp --help
```

- Chỉ dùng `excel-mcp` cho file `.xlsx` thông thường (đọc/kiểm tra/xuất bảng). **Không** dùng `excel-mcp` hay `openpyxl` để lưu file hồ sơ KCS `.xlsm` (phải đi qua luồng KCS dossier + Excel COM để giữ nguyên macro, ActiveX, công thức và vùng in).

### 3.3. `word-mcp` (`GongRzhe/Office-Word-MCP-Server`)

Repo: `https://github.com/GongRzhe/Office-Word-MCP-Server` (yêu cầu Python `>=3.11`).

```powershell
cd <PROJECTS_ROOT>
git clone https://github.com/GongRzhe/Office-Word-MCP-Server.git Office-Word-MCP-Server
cd Office-Word-MCP-Server
uv sync
```

Kiểm tra nhanh sau khi cài:

```powershell
.venv\Scripts\python.exe -c "import word_document_server.main; print('word-mcp OK')"
```

- Entry point chạy trực tiếp là `<PROJECTS_ROOT>\Office-Word-MCP-Server\word_mcp_server.py`.

## 4. Đăng ký các MCP server vào AGY (`mcp_config.json`)

> **Quan trọng:** File cấu hình MCP của **AGY CLI** và **Antigravity IDE** là **tách biệt**. Sửa file của IDE không tự áp dụng cho CLI (và ngược lại). Theo quy tắc trong [`GEMINI.md`](../GEMINI.md), AGY không tự ý sửa cấu hình host MCP khi chưa được người dùng xác nhận.

Chọn đúng file cấu hình tương ứng với host đang dùng:

- **Antigravity CLI (`agy`):** `%USERPROFILE%\.gemini\config\mcp_config.json` (`~/.gemini/config/mcp_config.json`)
- **Antigravity IDE / App:** `%USERPROFILE%\.gemini\antigravity\mcp_config.json` (hoặc mục `... > MCP Servers` trong giao diện IDE)

Mở file trên (tạo mới nếu chưa có) và **gộp thêm** các mục cần dùng vào bên trong `"mcpServers"` (giữ nguyên các MCP server khác đã cấu hình). Thay `<REPO_ROOT>` và `<PROJECTS_ROOT>` bằng đường dẫn tuyệt đối thực tế trên máy (dùng `\\` trong JSON trên Windows):

```json
{
  "mcpServers": {
    "kcs": {
      "command": "<REPO_ROOT>\\.venv\\Scripts\\python.exe",
      "args": [
        "-m",
        "kcs_mcp"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    },
    "autocad-mcp": {
      "command": "<PROJECTS_ROOT>\\autocad-mcp\\.venv\\Scripts\\python.exe",
      "args": [
        "<PROJECTS_ROOT>\\autocad-mcp\\server.py"
      ],
      "env": {
        "AUTOCAD_MCP_BACKEND": "com",
        "CAD_PROGID": "AutoCAD.Application.25",
        "CAD_LAUNCH": "never",
        "ACCORECONSOLE_PATH": "C:\\Program Files\\Autodesk\\AutoCAD 2025\\accoreconsole.exe",
        "TOOL_PROFILE": "full",
        "ENABLE_3D": "true",
        "DISCOVERY_MODE": "search",
        "PYTHONUTF8": "1"
      }
    },
    "excel-mcp": {
      "command": "<PROJECTS_ROOT>\\excel-mcp-server\\.venv\\Scripts\\python.exe",
      "args": [
        "-m",
        "excel_mcp",
        "stdio"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    },
    "word-mcp": {
      "command": "<PROJECTS_ROOT>\\Office-Word-MCP-Server\\.venv\\Scripts\\python.exe",
      "args": [
        "<PROJECTS_ROOT>\\Office-Word-MCP-Server\\word_mcp_server.py"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```

Lệnh PowerShell **chỉ đọc** tại `<REPO_ROOT>` để in sẵn block JSON với đường dẫn thật của máy (giả định các MCP ngoài nằm cùng thư mục cha của `kcs-tool`, không sửa file nào):

```powershell
$repo = (Resolve-Path ".").Path
$root = Split-Path $repo -Parent
@{
  kcs = @{
    command = Join-Path $repo ".venv\Scripts\python.exe"
    args    = @("-m", "kcs_mcp")
    env     = @{ PYTHONUTF8 = "1" }
  }
  "autocad-mcp" = @{
    command = Join-Path $root "autocad-mcp\.venv\Scripts\python.exe"
    args    = @(Join-Path $root "autocad-mcp\server.py")
    env     = @{
      AUTOCAD_MCP_BACKEND = "com"
      CAD_PROGID          = "AutoCAD.Application.25"
      CAD_LAUNCH          = "never"
      ACCORECONSOLE_PATH  = "C:\Program Files\Autodesk\AutoCAD 2025\accoreconsole.exe"
      TOOL_PROFILE        = "full"
      ENABLE_3D           = "true"
      DISCOVERY_MODE      = "search"
      PYTHONUTF8          = "1"
    }
  }
  "excel-mcp" = @{
    command = Join-Path $root "excel-mcp-server\.venv\Scripts\python.exe"
    args    = @("-m", "excel_mcp", "stdio")
    env     = @{ PYTHONUTF8 = "1" }
  }
  "word-mcp" = @{
    command = Join-Path $root "Office-Word-MCP-Server\.venv\Scripts\python.exe"
    args    = @(Join-Path $root "Office-Word-MCP-Server\word_mcp_server.py")
    env     = @{ PYTHONUTF8 = "1" }
  }
} | ConvertTo-Json -Depth 5
```

Sau khi lưu file cấu hình, **khởi động lại / reload `agy`** (hoặc reload IDE).

## 5. Xác minh trong phiên `agy`

1. Mở terminal tại `<REPO_ROOT>` và chạy `agy`.
2. AGY tự động nạp [`GEMINI.md`](../GEMINI.md) và [`AGENTS.md`](../AGENTS.md) ở gốc repo — không cần cấu hình rule thủ công.
3. Gõ `/mcp` trong `agy` để xác nhận các server đã kết nối và lộ tool:
   - `kcs`: có các tool lõi (`start`, `check`, `pipe_catalog`, `ocr_status`, ...).
   - `autocad-mcp`: hiển thị 6 tool (`drawing_info`, `entity_list`, `cad_batch`, `search_tools`, `describe_tool`, `call_tool`) khi bật `DISCOVERY_MODE=search`; muốn thử kết nối COM live, mở sẵn AutoCAD trên máy trước.
   - `excel-mcp`: hiển thị bộ tool Excel (46 tool trên v2.3.x).
   - `word-mcp`: hiển thị bộ tool Word (`get_document_text`, `get_document_info`, `add_paragraph`, ...).
4. Luôn kiểm tra tên server và chữ ký tool thực tế trước khi chạy tác vụ; không giả định cấu hình giữa các máy giống hệt nhau.

## 6. Thiết lập tùy chọn theo nhu cầu

### 6.1. Dữ liệu OCR tiếng Việt/Anh (cho PDF bản vẽ / cống)

`kcs-tool` dùng Tesseract đóng gói sẵn trong `pymupdf`, chỉ cần tải `vie.traineddata` và `eng.traineddata` về thư mục per-user (chỉ tải khi người dùng duyệt):

```text
uv run kcs ocr --status
uv run kcs ocr --setup
```

Xem kỹ URL (`tesseract-ocr/tessdata_fast`) và thư mục đích từ bước dry-run `--setup`; chỉ sau khi đồng ý mới chạy:

```text
uv run kcs ocr --setup --confirm
```

### 6.2. Chạy kiểm thử nền (khi cài `--extra dev`)

```powershell
uv run pytest -m "not requires_excel and not requires_tessdata"
```

### 6.3. Khởi tạo workspace cho công việc mới

Mỗi công trình / đợt nghiệm thu là một thư mục độc lập dưới `workspaces/<ten-cong-viec>/`:

- Đặt dữ liệu nguồn read-only trong `workspaces/<ten-cong-viec>/input/`.
- Luôn chọn rõ workspace khi chạy từ gốc repo (`kcs --workspace "workspaces/<ten-cong-viec>" ...` hoặc truyền `root="workspaces/<ten-cong-viec>"` khi gọi MCP).
- Không tạo file đầu ra ở thư mục gốc repo và không dùng `workspaces/_legacy/` làm workspace hiện hành.

## 7. Xử lý nhanh các lỗi thường gặp

| Triệu chứng | Nguyên nhân & cách xử lý |
|---|---|
| `agy` không thấy tool `kcs` hoặc các MCP ngoài | Chạy `/mcp` để kiểm tra. Xác nhận đã sửa đúng `~/.gemini/config/mcp_config.json` (không nhầm sang file của IDE), kiểm tra đường dẫn `.venv\Scripts\python.exe` tồn tại, rồi restart `agy`. |
| `autocad-mcp` chỉ thấy 6 tool trong `/mcp` | Bình thường khi bật `DISCOVERY_MODE=search` (mặc định từ v1.8.0 để tiết kiệm token). Toàn bộ ~257 tool vẫn gọi được qua `search_tools` / `describe_tool` / `call_tool`. |
| `autocad-mcp` báo không tìm thấy AutoCAD khi gọi `drawing_info` | Do đặt `CAD_LAUNCH=never`: hãy mở sẵn AutoCAD trên máy trước và kiểm tra `CAD_PROGID` khớp đúng phiên bản AutoCAD đang cài. |
| Đã nâng cấp `excel-mcp` / `autocad-mcp` / `word-mcp` nhưng AGY vẫn hiện tool bản cũ | Tiến trình MCP cũ vẫn đang chạy nền trong phiên AGY hiện tại; thoát và mở lại `agy` (hoặc reload `/mcp`). Nếu nâng cấp bị khóa file `.pyd` trên Windows, đóng các phiên `agy` trước khi chạy `uv sync`. |
| Chạy trực tiếp `.venv\Scripts\kcs.exe` báo `uv trampoline failed to canonicalize script path` | Dùng `uv run kcs ...` cho CLI; cấu hình MCP luôn trỏ thẳng tới `.venv\Scripts\python.exe` với `args: ["-m", "kcs_mcp"]`. |
| `uv sync` lỗi tải/cài wheel NVIDIA CUDA trên máy không có GPU | Dùng `uv sync --no-default-groups --group cpu`. |
| Lỗi Excel COM khi điền/xuất PDF `.xlsm` | Cần chạy trên Windows có Microsoft Excel cài đặt sẵn (không dùng `openpyxl` hoặc `excel-mcp` để lưu `.xlsm`). |
| Thay đổi code trong repo nhưng `gitnexus` báo index cũ | Chạy `node .gitnexus/run.cjs analyze --index-only` tại `<REPO_ROOT>` (tùy chọn, chỉ cần khi phát triển code). |
