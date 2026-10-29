<!-- GSD:project-start source:PROJECT.md -->

## Project

**KCS Tool**

KCS Tool là bộ công cụ cục bộ cho kỹ sư KCS nền đường, được Antigravity điều phối qua CLI và MCP trên một máy Windows. Công cụ đọc bản vẽ mặt cắt ngang và dữ liệu liên quan, nhận diện các đường đen/hiện trạng, thiết kế, hoàn công và ranh giới lớp K; sau đó tính diện tích, khối lượng theo khoảng lý trình, cắt lớp đắp K95/K98 có bước duyệt, và xuất lại bản vẽ cùng hồ sơ KCS theo mẫu.

V1 tập trung làm trọn luồng đắp nền K95/K98 bằng chính bộ hồ sơ mẫu trong `templates/` làm nguồn quy tắc và bộ kiểm thử chuẩn. Mọi kết quả phải có dấu vết đủ để người dùng kiểm tra nguồn hình học, công thức, nội suy, làm tròn và dữ liệu đã điền vào hồ sơ.

**Core Value:** Tạo ra số liệu diện tích và khối lượng K95/K98 có thể kiểm chứng, khớp hồ sơ mẫu đã duyệt sau cùng quy tắc làm tròn.

### Constraints

- **Nền tảng**: Chạy cục bộ trên Windows cùng Antigravity, AutoCAD và Microsoft Office — đây là môi trường làm việc thực tế của người dùng.
- **Tích hợp**: Cung cấp cả CLI và MCP nhưng dùng chung một lõi tính toán — tránh hai cách tính cho cùng một dữ liệu.
- **An toàn dữ liệu**: File nguồn chỉ đọc; DWG/XLSM/PDF đầu ra luôn là bản sao mới — tránh mất hoặc làm hỏng hồ sơ đã duyệt.
- **Độ chính xác**: Golden tests phải khớp số liệu mẫu sau cùng quy tắc làm tròn — sai khác phải được báo theo từng mặt cắt và từng bước tính.
- **Khả năng kiểm toán**: Mỗi kết quả lưu nguồn đầu vào, phiên bản cấu hình, đường đã chọn, diện tích, khoảng cách, công thức và quyết định duyệt — số cuối không được là “hộp đen”.
- **Tương thích hồ sơ**: Khi điền `.xlsm`, phải bảo toàn macro, công thức, định dạng, vùng in và cấu trúc sheet của template.
- **Nhận dạng**: PDF/ảnh chỉ được dùng để tính sau khi người dùng xác nhận chuẩn tỷ lệ và hình học — không coi OCR/vision là nguồn sự thật tuyệt đối.
- **Phạm vi v1**: K95/K98 trước; các loại đào/đắp khác chỉ được thêm sau khi luồng dọc đã chạy và được đối chiếu thành công.

<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->

## Technology Stack

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.12.10 (require `>=3.10,<3.14`) | Shared calculation core, CLI, KCS MCP adapter | Already on this machine. Wheels exist for shapely/ezdxf/pywin32/pymupdf. Same language as AutoCAD MCP and Excel MCP, so Antigravity stays in one runtime for the core. 3.13 wheels exist but 3.12 is the conservative local default. |
| AutoCAD (host) + AutoCAD MCP | Local install; MCP `D:\projects\autocad-mcp` v3.0.0 | **In-process DWG** open / DXF export / draw / save copy / plot | Sample `BVHC dao dap dot 13.dwg` is **AC1021** (AutoCAD 2007/2008/2009 format), 16.8 MB. ezdxf cannot read DWG. AutoCAD MCP already exposes `drawing` (`open`, `save`, `save_as_dxf`, `plot_pdf`), `entity`, `layer`, `annotation`, and `system` (`execute_lisp`). Reuse it. Never save the source DWG. |
| Microsoft Excel (host) + pywin32 COM | Office already installed; pywin32 **312** | **XLSM copy/fill/recalc/PDF** | K98 templates contain `xl/vbaProject.bin`. Both K95 and K98 contain ActiveX (`ctrlProps`), OLE (`embeddings/oleObject1.bin`), VML form controls, `printerSettings`, and `externalLinks`. openpyxl cannot be trusted to save those. Excel COM can. |
| `mcp` Python SDK | **1.27.2** installed locally; pin `mcp[cli]>=1.17,<2` | KCS MCP server (stdio) | Antigravity already runs AutoCAD MCP and Excel MCP on mcp **1.27.2**. Upstream current is mcp **2.1.1** (2026-07-28 spec, `MCPServer` API). Do not take 2.x in v1. Use `mcp.server.fastmcp.FastMCP` like autocad-mcp. |
| uv | **0.11.28** (already installed) | Project/venv/lockfile | Already on PATH. Faster and simpler than Poetry/pip-tools for a greenfield `pyproject.toml`. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| ezdxf | **1.4.4** (`>=1.4.4,<2`) | Offline DXF parse/write | After AutoCAD MCP `drawing.save_as_dxf` (or a committed fixture DXF). Native I/O is DXF only (R12–R2018). DWG is `odafc` + ODA File Converter — **not v1**. |
| shapely | **2.1.2** (`==2.1.2`) | 2D polygon area, intersection, difference, buffer, `offset_curve` | Cross-section closed polygons and K95/K98 layer slices. Pin exact: `offset_curve` orientation depends on bundled GEOS (changed at GEOS 3.11). Validate with `is_valid` / `make_valid` before `area`. |
| openpyxl | **3.1.5** (`>=3.1.5,<4`) | Read xlsx/xlsm/csv-adjacent workbooks; write **new** quantity `.xlsx` | Read-only inspection of KCS templates and quantity books (`data_only=True` for cached values, `keep_vba=True` only if inspecting). Write new quantity workbooks. **Do not `save()` a KCS `.xlsm`.** |
| PyMuPDF (`pymupdf`) | **1.28.2** (`>=1.28.2,<2`) | Vector PDF path extraction + raster pixmap | `Page.get_drawings()` for vector PDFs; `get_pixmap()` for scans. Page space is top-left, not metres. Always stop for human scale/tim/elevation confirm. |
| pydantic | **2.13.4** (`>=2.13,<3`) | Input/config/result/audit models; `Decimal` fields | Station ranges, layer maps, area/volume results, audit JSON. JSON mode serializes `Decimal` as **strings** — keep it that way. |
| pywin32 | **312** (`>=312`) | Excel COM; optional AutoCAD COM fallback | `win32com.client` for Excel `Workbooks.Open`, cell write, `CalculateFull`, `Save`, `ExportAsFixedFormat`. AutoCAD MCP is preferred for CAD; COM is the Excel path. |
| pytest | **9.1.1** (`>=8,<10`) | Unit + golden-file tests | `src/` layout, `--import-mode=importlib`. Compare Decimal-quantized JSON to committed fixtures. |
| Stdlib | Purpose |
|--------|---------|
| `decimal.Decimal` | Quantity arithmetic and documented rounding. Do **not** use builtin `round()` (banker's rounding) or float equality. Template quantity book already shows `438.18999999999994`. |
| `argparse` | CLI. Same functions the MCP server calls. |
| `json` + `pathlib` + `csv` + `shutil` + `zipfile` + `logging` + `dataclasses` | Config, audit JSON, CSV ingest, byte-copy XLSM, inspect OOXML parts, logs. |
| `unittest.mock` | Optional CAD/Excel host fakes in tests. |
| Library | Version seen | When (not now) |
|---------|--------------|----------------|
| Prefect FastMCP | PyPI **3.4.7**; excel-mcp has **2.14.7** | Never in kcs-tool. Excel MCP already uses FastMCP 2; autocad-mcp uses SDK FastMCP. Extra framework, no gain. |
| mcp 2.x | **2.1.1** | After v1 is golden-tested against Antigravity. Breaking API (`MCPServer`). |
| ODA File Converter + `ezdxf.addons.odafc` | External installer | Only if we must ingest DWG without AutoCAD. Official ezdxf docs: DWG is not native; spawning the converter is a security issue. |
| xlwings | — | Nicety over pywin32. Skip; Office + pywin32 is enough. |
| pandas / numpy (direct) | numpy is a shapely wheel dep | Spreadsheets here are ragged KCS forms, not dataframes. `K4=438.18999999999994` is a warning, not a reason to add pandas. |
| Pillow | **12.3.0** | PyMuPDF pixmaps write PNG without it. |
| pytesseract / OpenCV | — | Raster OCR. v1 requires human review; Antigravity vision is enough for proposals. |
| pytest-regressions / syrupy | — | Extra snapshot machinery. Commit quantized JSON and `assert expected == actual`. |
| python-docx / Word MCP | Word MCP already installed | Cover `0.Bia A3.docx` is out of K95/K98 fill scope. |
| Civil 3D MCP C# plugin | `D:\projects\civil3d-mcp` | Alignment/surface/corridor/volume APIs are **out of scope for v1**. Do not compute K95/K98 inside Civil 3D. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| uv 0.11.28 | venv, lock, run | `uv sync` / `uv run pytest`. Do not share AutoCAD MCP's 3.11 venv. |
| ruff **0.16.4** | lint + format | One tool. Skip black/isort/flake8. |
| pytest 9.x | tests | `pythonpath = ["src"]`, `addopts = ["--import-mode=importlib"]`. Mark Excel/AutoCAD tests `requires_excel` / `requires_acad`. |
| PYTHONUTF8=1 | Windows console + Vietnamese paths | Observed: K95 sheet `Lýtrinh` / `ĐO CHAT` crash cp1252 stdout. Filenames in `templates/` are Vietnamese. |
| Existing MCP hosts (not dependencies) | Agent I/O | AutoCAD MCP, Excel MCP (read-only ad-hoc), Word MCP unused in v1, Civil 3D MCP unused in v1. **Do not nest MCP servers.** Antigravity orchestrates. |

## Host vs core (do not mix)

| Operation | Where | Why |
|-----------|-------|-----|
| Read source DWG | AutoCAD MCP `drawing.open` then `save_as_dxf` to a **work copy** | Native DWG, SHX/TTF, AC1021. Core never opens `.dwg`. |
| Parse geometry | ezdxf on that DXF (or a golden DXF) | Headless, testable, no AutoCAD in CI. |
| Area / layer cut / AEA volume | shapely + Decimal in `kcs_core` | One numeric path for CLI, MCP, tests. |
| Preview K-layer | Return GeoJSON/JSON + optional PNG; AutoCAD draw only after approve | Matches checkpoint requirement. |
| Write annotated DWG | AutoCAD MCP on a **SaveAs copy**, never the source | True DWG, layers, hatches, Vietnamese text. |
| Read quantity `.xlsx`/`.csv` | openpyxl / `csv` in core | Headless. |
| Fill KCS `.xlsm` + PDF | `shutil.copy2` then Excel COM | VBA, ActiveX, print areas, external links survive. |
| Audit JSON | pydantic `Decimal` as strings | Diffable golden files. |

## Language choice (Python vs C# vs Node)

| | Python core | C# in Civil 3D plugin | Node (civil3d-mcp style) |
|--|-------------|------------------------|---------------------------|
| shapely-class geometry | Yes | Need NetTopologySuite / custom | Turf/jsts, weaker CAD DXF |
| ezdxf | Yes | netDxf is DXF-only too | No first-class ezdxf |
| Golden tests without CAD | pytest + DXF/JSON | Needs Civil 3D loaded | Possible but ecosystem mismatch |
| Excel XLSM + PDF | pywin32 COM | Excel Interop, second host | ExcelJS destroys VBA |
| Already installed here | AutoCAD MCP + Excel MCP are Python | Plugin exists but C3D objects are out of scope | civil3d-mcp is a CAD bridge, not a calc core |
| Antigravity CLI loop | `uv run kcs` | NETLOAD + TCP plugin | Extra runtime |

## Installation

# Interpreter: Windows CPython 3.12 (this machine: 3.12.10)

# Do not use WSL Python for pywin32 / AutoCAD / Excel.

# or add to existing pyproject.toml

# Runtime env (User or venv activation)

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| AutoCAD MCP DXF export + ezdxf | ezdxf `odafc` / ODA File Converter | Headless DWG with no AutoCAD. Not v1: extra install, GUI converter, ezdxf security warning. |
| AutoCAD MCP DXF export + ezdxf | pywin32 AutoCAD COM entity dump | Fine as a fallback if File IPC LISP is flaky; slower on a 16 MB drawing; still requires AutoCAD. Prefer one CAD path: MCP. |
| AutoCAD MCP DXF export + ezdxf | ezdwg / LibreDWG / Aspose.CAD | Unproven or GPL or commercial. AutoCAD is already licensed here. |
| shapely | GEOS C# / NetTopologySuite / Clipper | Only if the kernel moved to C#. Do not mix two geometry engines. |
| shapely | QGIS / geopandas / CAD kernel (OpenCASCADE, CadQuery) | Overkill. These are 2D section polygons, not GIS or 3D solids. |
| Excel COM + pywin32 | openpyxl `keep_vba=True` save | Official docs: VBA is an opaque zip copy and **not usable**. Templates also have ActiveX/OLE/VML/printerSettings. Will corrupt KCS. |
| Excel COM + pywin32 | Excel MCP write tools | Excel MCP is openpyxl. Use it to **read** xlsx in chat, not to write `.xlsm`. |
| Excel COM + pywin32 | xlwings | Same COM, extra wrapper. Add only if COM boilerplate becomes painful. |
| `ExportAsFixedFormat` | ReportLab / WeasyPrint / Word PDF | Would redraw KCS print layout. Templates already have print areas. |
| PyMuPDF `get_drawings` | pypdf / pdfminer / pdfplumber | Text-first. Weak vector path access. |
| PyMuPDF pixmap + human review | Tesseract OCR as truth | Explicitly out of scope: unreviewed raster must not enter quantities. |
| mcp 1.x FastMCP | mcp 2.1.1 `MCPServer` | After Antigravity is verified on the 2026-07-28 spec. |
| mcp 1.x FastMCP | Prefect FastMCP 2/3 | excel-mcp already uses it; do not add a second MCP framework to kcs-tool. |
| argparse | typer / click | Nice help text. Stdlib is enough for `kcs ingest|compute|fill|audit`. |
| pytest + committed JSON | syrupy / pytest-regressions | Nested engineering JSON wants **exact post-round strings**, not `numpy.isclose`. Stdlib json is the golden format. |
| Python 3.12 | 3.11 (MCP venvs) or 3.13 | 3.11 works (local MCP venvs). 3.13 has wheels. Stay on 3.12 unless forced. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| ezdxf as a DWG reader/writer | Official: DXF only. `odafc` shells out to ODA. | AutoCAD MCP `save_as_dxf` / `drawing.save` on a copy |
| openpyxl `Workbook.save` on KCS `.xlsm` | Strips or breaks VBA, ActiveX, OLE, printer settings | `shutil.copy2` + Excel COM |
| Excel MCP for filling dossiers | Same openpyxl backend | Excel COM from `kcs_core` |
| Civil 3D corridor/surface `compute_volume` for v1 totals | Out of scope; different method than template AEA; not golden-testable offline | Python AEA on confirmed sections |
| Nested MCP (kcs MCP calling AutoCAD MCP) | Fragile, hard to test, double protocol | Antigravity calls each server; CLI calls core + optional COM |
| pandas | Ragged Vietnamese forms, float contamination | openpyxl + csv + Decimal |
| builtin `round()` / float `==` | Banker's rounding; template already has `438.18999999999994` | `Decimal.quantize` with mode reverse-engineered from templates (likely `ROUND_HALF_UP` to match Excel `ROUND`) |
| ReportLab / HTML-to-PDF | Rebuilds print layout badly | Excel `ExportAsFixedFormat`, `IgnorePrintAreas=False` |
| Web app, FastAPI, Docker, cloud OCR | Explicitly out of scope | Local CLI + MCP |
| Node quantity kernel | No shapely/ezdxf; ExcelJS kills macros | Python |
| C# quantity kernel in Civil 3D | Needs Civil 3D for every test; v1 forbids C3D object ingest | Python + DXF fixtures |
| Tesseract / OpenCV in v1 | Unreviewed OCR as numbers | PyMuPDF extract + mandatory human confirm |
| `ezdxf.addons.odafc` | External exec, security warning in official docs | AutoCAD |
| Saving `.xlsx` from an `.xlsm` | Microsoft: macros gone (`xlOpenXMLWorkbook` = 51 vs 52) | Always keep `.xlsm` |
| Updating external links on open | Templates have `xl/externalLinks/*`; prompts and silent number changes | `Workbooks.Open(..., UpdateLinks=0)` |
| Sharing AutoCAD MCP's `.venv` | Python 3.11 vs 3.12; unrelated P&ID deps (matplotlib, CTO) | Dedicated `kcs-tool` venv |

## Stack Patterns by Variant

- Ingest: AutoCAD MCP `drawing.open` (source, do not QSAVE) → `save_as_dxf` to `out/work/`. Core reads DXF.
- Output: AutoCAD MCP `drawing.save` / entity create on a **new path**. `plot_pdf` only if asked.
- Ingest from committed DXF/JSON fixtures extracted once from the golden DWG.
- Skip draw/plot tests (`requires_acad`).
- PyMuPDF `get_drawings` + `get_text` → candidate polylines in page space → **checkpoint** (scale, tim, elevations, layer assignment) → then shapely. No compute without confirm.
- PyMuPDF pixmap or Pillow-free PNG → user traces/confirms in Antigravity. Do not auto-vectorize in v1.
- `csv` / openpyxl only. Sample `BVHC dao dap dot 13.csv` is already `STT, K.cach toi tim, Cao do`. No CAD.
- Byte-copy template → Excel COM write **values** into mapped cells only → `CalculateFull` → save `.xlsm` → `ExportAsFixedFormat` PDF with print areas on. Leave macros, buttons, and formulas intact.
- Then and only then evaluate ODA File Converter. Not a v1 dependency.

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| Python 3.12 | ezdxf 1.4.4, shapely 2.1.2, pymupdf 1.28.2, pywin32 312, pydantic 2.13, mcp 1.27, pytest 9 | All require `>=3.10` except pywin32 `>=3.9`. Local MCP venvs are 3.11.9 — fine, but kcs-tool should be 3.12. |
| shapely 2.1.2 | Pin exact | GEOS comes in the wheel. `offset_curve` orientation changed at GEOS 3.11; do not let GEOS float across machines. |
| ezdxf 1.4.4 | DXF R12–R2018 read/write | Does not open the sample `.dwg` (AC1021). Export DXF from AutoCAD (R2013 or R2018 ASCII recommended). |
| openpyxl 3.1.5 | xlsx/xlsm read; xlsx write | Last PyPI release 2024-06-28. `keep_vba` is passthrough only. |
| mcp `>=1.17,<2` | Antigravity stdio, autocad-mcp, excel-mcp | Both local Python MCPs run **1.27.2**. mcp **2.1.1** is a different API. |
| pywin32 312 | Excel / AutoCAD COM on Windows | Matches PyPI latest and autocad-mcp venv. |
| Excel `ExportAsFixedFormat` | Installed PDF add-in | Official docs: errors if add-in missing. `IgnorePrintAreas=False`. `OpenAfterPublish=False`. |
| pydantic 2.13 | `Decimal` JSON as strings | Do not `PlainSerializer(float)` for quantities. |
| Sample DWG AC1021 | AutoCAD 2007–current can open | Save output as host default or a configured version; do not silently jump formats without recording it in audit JSON. |
| Vietnamese paths/text | Python 3.12 + PYTHONUTF8=1 + pathlib | Sheet names and filenames use `ý`, `Đ`, `+` in `Km30+087`. Never `open()` with cp1252. |

## Grounding from `templates/`

| Fact | Implication |
|------|-------------|
| `BVHC dao dap dot 13.dwg` header `AC1021`, 16.8 MB | Need AutoCAD for DWG; extract DXF/JSON once for tests; do not COM-walk every entity on every compute. |
| `plot.log` shows PDF reDirect, scale `1:0.213993` | Plot/PDF scale is not 1:1; never treat PDF page units as metres without confirm. |
| K95 `.xlsm`: no `vbaProject.bin`, but OLE + 70+ `ctrlProps` + printerSettings + 9 external links + 19 sheets | openpyxl save is still unsafe. |
| K98 `.xlsm`: has `vbaProject.bin` + same control/print/link parts + 20 sheets | Must stay `.xlsm` via Excel. |
| Sheets include `DATA`, `Lýtrinh`, `dtich`, `KL`, `PYC`, `NT`, `KT` | UTF-8 identifiers; map cells from templates, do not rebuild sheets. |
| Quantity xlsx formulas `=D4-E4-F4-I4`, cached `438.18999999999994` | Golden tests compare **post-rounding** values from the approved sample, not raw IEEE floats. |

## Sources

- PyPI JSON `ezdxf` **1.4.4**, `shapely` **2.1.2**, `openpyxl` **3.1.5**, `pymupdf` **1.28.2**, `pydantic` **2.13.4**, `mcp` **2.1.1** (current line) / local install **1.27.2**, `pytest` **9.1.1**, `pywin32` **312**, `ruff` **0.16.4**, `fastmcp` **3.4.7** — versions quoted from https://pypi.org/pypi/<name>/json on 2026-08-27. Local cross-check: autocad-mcp and excel-mcp venvs. Confidence: HIGH for those version strings.
- ezdxf odafc docs — https://ezdxf.readthedocs.io/en/stable/addons/odafc.html — DWG is not native; converter must be installed; security warning. Confidence: HIGH.
- openpyxl tutorial + `load_workbook` API — https://openpyxl.readthedocs.io/en/stable/tutorial.html — `keep_vba` preserves blobs, "this does NOT mean you can use it"; `data_only` is cached values. Confidence: HIGH.
- Shapely manual (docs labeled 2.1.1, 2026-08-20) — https://shapely.readthedocs.io/en/latest/manual.html — no validate-on-construct; `make_valid`; `offset_curve` GEOS orientation caveat. Confidence: HIGH.
- PyMuPDF recipes (docs through 1.28.2) — https://pymupdf.readthedocs.io/en/latest/recipes-drawing-and-graphics.html — `get_drawings()`, reconstruction not perfect. Confidence: HIGH.
- Python MCP SDK README — https://github.com/modelcontextprotocol/python-sdk — v2 current; "keep a `<2` upper bound … until you've migrated". Confidence: HIGH for the warning; MEDIUM that Antigravity would accept v2 today.
- Excel VBA `ExportAsFixedFormat` — https://learn.microsoft.com/en-us/office/vba/api/excel.workbook.exportasfixedformat — PDF, print areas. Confidence: HIGH.
- Excel VBA `Workbooks.Open` — https://learn.microsoft.com/en-us/office/vba/api/excel.workbooks.open — `UpdateLinks` 0/3; programmatic macros enabled. Confidence: HIGH.
- Excel VBA `Application.CalculateFull` — https://learn.microsoft.com/en-us/office/vba/api/excel.application.calculatefull. Confidence: HIGH.
- Pydantic standard library types — `Decimal` JSON serializes as string. Confidence: HIGH.
- pytest good practices — src layout, importlib mode. Confidence: HIGH.
- Autodesk DWG version codes article (fetch 403 from this environment) — https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/drawing-version-codes-for-autocad.html — AC1021 = AutoCAD 2007–2009. Sample file header observed as `AC1021`. Confidence: MEDIUM for the marketing-name mapping, HIGH that the file is AC1021.
- Local MCP trees: `D:\projects\autocad-mcp`, `D:\projects\excel-mcp-server`, `D:\projects\civil3d-mcp`, `C:\Users\ngleh\.gemini\config\mcp_config.json`. Confidence: HIGH.
- Local templates under `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/`. Confidence: HIGH.

<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:

- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

## AutoLISP rules (including /gsd-fast)

Before any AutoLISP change, including work through `/gsd-fast`, read and follow repo-root `docs/autolisp.md`. In particular, DAP's fixed peer-search bounds must include its actual mandatory Taluy/bottom sources, not just the ray pocket; never recursively enlarge those bounds through peers or print frames. This is a project-scoped requirement; it does not modify the globally installed GSD workflow.

## Antigravity / agy

The agy (Antigravity CLI) agent loads repo-root `GEMINI.md` for its tool routing (excel-mcp / kcs / autocad-mcp first choice, throwaway scripts only under `scratch/`). Claude Code still uses this `CLAUDE.md`. Do not duplicate that routing table here — keep it in `GEMINI.md` so there is one source.

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
