# GEMINI.md — Antigravity (agy) workspace routing for KCS Tool

This workspace is `D:\cty566\kcs-tool`. Keep the working directory here.

This file is the first-choice routing table for agy (Antigravity CLI) in this repo.
Use the named MCP servers / `uv run kcs` before reaching for ad-hoc Python.

## First choice by task

| Task | First choice |
|------|--------------|
| Bóc khối lượng cống tròn | Trước mọi bóc cống tròn, đọc `docs/cong-tron.md`. Số đã có thì excel-mcp, đường dẫn tuyệt đối. Không bịa m³. Hàng dưới vẫn là danh mục PDF, không phải m³. |
| Cống tròn: danh mục từ PDF `templates/cong_tron` ra Excel | MCP `kcs` tool `pipe_catalog(source, xlsx)`, hoặc `uv run kcs pipe --catalog --source <pdf> --xlsx <new.xlsx>`. **Một lần gọi.** Không viết `scratch/inspect_*.py`, không tự lật từng trang. File ra là đường kính / lý trình / số cửa, **không phải m³**. Không bịa khối lượng bê tông. |
| Tổng hợp Cống hộp & HCDS giao khoán | Trước mọi tổng hợp cống hộp và HCDS giao khoán, đọc `docs/cong-hop-hcds.md`. Chỉ lấy dữ liệu từ các sheet `visible`, đơn vị thuê khoán là Công ty 564 (MST: 2900871998), đơn giá theo Phụ lục HĐ số 1020/2024/HĐ-HL, định dạng chuẩn 4 sheet như ban đầu. |
| Inspect or export `.xlsx` in this repo | MCP server id `excel-mcp` — tools `get_workbook_metadata`, `read_data_from_excel`, `write_data_to_excel`, `create_workbook`. Pass **absolute Windows paths**. |
| KCS runs, quantities, approvals, dossier | MCP server id `kcs`, or `uv run kcs` from this repo. Same `kcs_core`. Do not reimplement quantities in a side script. |
| DWG open / DXF export / draw | MCP server id `autocad-mcp`. Open source drawings read-only; write only `SaveAs` copies under `out/` or `runs/`. **Never QSAVE the source DWG.** |
| Fill a KCS `.xlsm` | `uv run kcs` / `kcs` MCP dossier path (Excel COM inside `kcs_core`). `excel-mcp` must **not** save a KCS `.xlsm`; `openpyxl Workbook.save` on a KCS `.xlsm` is forbidden. |
| Ảnh chấm chuyến TimeMark trong templates/xe_may/images | Trước mọi ngày, đọc `docs/cham-chuyen.md` rồi `uv run kcs cham <thư-mục-ngày>` một lần. Không mở ảnh trước lệnh. Không sửa sổ tháng. |

`excel-mcp` here is haris-musa's server (`D:\projects\excel-mcp-server`) — do not use
Claude Code `@negokaz` excel tool names; they are a different server.

## If the tools are not available

If `excel-mcp`, `kcs`, or `autocad-mcp` tools are not in the tool list, tell the user to
run `/mcp` and inspect `C:\Users\ngleh\.gemini\config\mcp_config.json` for those three
server ids. Do not silently fall back to ad-hoc Python.

Two different files, do not confuse them:

- agy CLI loads `C:\Users\ngleh\.gemini\config\mcp_config.json` (the one above).
- The Antigravity **IDE** file `C:\Users\ngleh\.gemini\antigravity\mcp_config.json` is
  separate and currently gitnexus-only. This repo does not merge the IDE file.

## Elsewhere rule (scratch scripts)

Do not use a home-directory conversation scratch folder as the first Excel/CAD/KCS
inspect or export path. If a throwaway script is genuinely unavoidable, write it under
this repo `scratch/` and run it with `uv run python`, then delete it.
A culvert PDF index is not unavoidable: call `pipe_catalog` once. Repeated edits of
`scratch/inspect_*.py` are what stall on Antigravity "Verification Required".
Never run `python -c` or `uv run python -c`. That inline command is the other thing
Antigravity stops with "Verification Required". Read an `.xlsx` with `excel-mcp`.

## Do not nest MCP

`kcs` must not call AutoCAD MCP or Excel MCP. Antigravity orchestrates the servers.

## Expected `mcpServers` (subset of the live agy CLI config)

Only these three are this workspace's default path. Do not add a project plugin that
re-spawns them. `civil3d-mcp` and `word-mcp` are not part of the KCS v1 default path.

```json
{
  "mcpServers": {
    "kcs": {
      "command": "D:\\cty566\\kcs-tool\\.venv\\Scripts\\python.exe",
      "args": ["-m", "kcs_mcp"]
    },
    "excel-mcp": {
      "command": "D:\\projects\\excel-mcp-server\\.venv\\Scripts\\python.exe",
      "args": ["-m", "excel_mcp", "stdio"]
    },
    "autocad-mcp": {
      "command": "D:\\projects\\autocad-mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "autocad_mcp"],
      "env": { "AUTOCAD_MCP_BACKEND": "auto" }
    }
  }
}
```

## Chấm chuyến xe (TimeMark)

Đọc `docs/cham-chuyen.md` trước, mọi ngày. Quy tắc chấm, file cham*, vision và sổ tháng nằm ở đó. Không chép lại vào file này.
