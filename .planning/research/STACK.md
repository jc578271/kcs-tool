# Stack Research

**Domain:** v1.1 culvert takeoff + verified PDF vector/scan extract (dimensions, notes, rebar/quantity tables)
**Researched:** 2026-09-08
**Confidence:** MEDIUM. HIGH for what is installed and which PyMuPDF APIs exist. MEDIUM for Tesseract-via-PyMuPDF wiring from official 1.28.2 docs. **No OCR/table accuracy score** — none was measured.

**Decision:** add **no pip packages** for v1.1 extract. Reuse pymupdf 1.28.2. Optional **host** Tesseract 5 + `vie`/`eng` tessdata, called through that library. Do not reopen AEA/shapely/GoldenProfile.

## Recommended Stack

### Already locked (leave alone)

| Technology | Installed 2026-09-08 | Pin | v1.1 role |
|------------|----------------------|-----|-----------|
| CPython | 3.12.10 `.venv` | `>=3.10,<3.14` | One core, CLI + MCP |
| pymupdf | **1.28.2** (lock = venv = PyPI 2026-08-06) | `>=1.28.2,<2` | Vector text, drawings, pixmap, `find_tables`, Tesseract bridge |
| openpyxl | 3.1.5 | `>=3.1.5,<4` | Read books; write **new** quantity/material/order `.xlsx` |
| pywin32 | 312 | `>=312` | Excel COM PDF of those new books |
| mcp | **1.29.1** in venv (older notes said 1.27.2) | `>=1.17,<2` | FastMCP stdio. Stay off 2.x |
| shapely / ezdxf | 2.1.2 / 1.4.4 | existing | Unchanged |
| Decimal | stdlib | — | `Decimal(str(...))` for every number |
| uv | 0.11.28 | — | No `uv add` for OCR |

### v1.1 delta (capabilities, not packages)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| pymupdf `get_text("words"\|"dict"\|"rawdict")` + `get_texttrace()` | installed | Vector text and rotated dimension labels | Already used for station words. `get_texttrace` has `dir`/`bbox`/`chars`. Zero new deps. |
| pymupdf `Page.find_tables(clip=…)` + `Table.extract()` | installed | Ruled-table **proposals** | `extract()` is `list[list[str]]`. Do not `to_pandas()`. Always clip on CAD sheets. |
| pymupdf `Pixmap.pdfocr_tobytes` (prefer) / `Page.get_textpage_ocr` | installed | Local OCR into the same TextPage model | MuPDF calls Tesseract in C. No pytesseract, no Pillow. |
| Tesseract **host** + `vie` + `eng` tessdata | **not on this machine** | Clear scans / SHX-as-strokes after rasterize | Apache-2.0. Documented Windows installer: UB Mannheim `tesseract-ocr-w64-setup-5.5.3.20260724.exe` (wiki 2026-07-24). **Install not run here** — PATH, tessdata layout, and `vie` packaging unverified until `health` passes. |
| Existing Excel COM + openpyxl | as above | Quantity XLSX/PDF | New files only. `_Chuan.xlsx` is not golden. |

### Supporting

| Item | When |
|------|------|
| No new Python library | Vector + clipped tables + pixmap OCR all exist in 1.28.2 |
| Host `vie.traineddata` + `eng` | Only if a confirmed clip lacks trustworthy vector text |
| pytest marker `requires_tesseract` | OCR tests; vector fixtures stay host-free |

### Development tools

| Tool | Notes |
|------|-------|
| MCP/CLI `health` (to add) | pymupdf version, tessdata path, `vie`/`eng` present. Do not launch Excel/AutoCAD |
| PYTHONUTF8=1 | Unchanged |

## Installation

```bat
REM No uv add.
REM Optional, after a human install of Tesseract 5 x64 + vie.traineddata:
REM Do not rely on auto-discovery (PyMuPDF install docs through 1.28.2).
setx TESSDATA_PREFIX "C:\Program Files\Tesseract-OCR\tessdata"
```

Call OCR with an **explicit** `tessdata=` path. English is the documented installer default; `vie` is a separate tessdata file (repo copy is 7.4 MB). Until `health` sees both langs, treat OCR as unavailable.

```bash
uv sync
set PYTHONUTF8=1
```

## Verified baseline (local probe 2026-09-08)

`.venv\Scripts\python.exe`. No installs. Culvert PDF opened locally for **counts/API shapes only**.

| Check | Result |
|-------|--------|
| pymupdf 1.28.2 | `get_text`, `get_drawings`, `get_pixmap`, `get_texttrace`, `find_tables`, `get_textpage_ocr` present |
| `get_textpage_ocr()` / `get_tessdata()` | `RuntimeError: No tessdata specified and Tesseract is not installed` |
| `tesseract` on PATH / `TESSDATA_PREFIX` | missing / unset |
| `get_layout()` | `None` (warns about `pymupdf_layout`) |
| pytesseract, rapidocr, paddleocr, easyocr, PIL, cv2 | not installed |
| BVTC PDF | 57 pages, rotation **270** all; 56 with words, 1 with zero; drawings on all. Page 2 vector text includes Vietnamese diacritics (count only) |
| `find_tables()` unclipped | 38/57 pages ≥1 table; many are a page-frame ~5×6, not a schedule. **Detection ≠ correctness** |

KM122 BVTC is mostly born-digital. OCR is fallback, not the default number path.

## Minimum integration (same `pdfimg` module)

1. **Vector (default):** existing region clip → words/rawdict/texttrace → Decimal parse, keep original string → propose, do not approve. `get_texttrace` does not synthesize spaces. Record page rotation. Language id for Tesseract is `vie`, not `vi`.
2. **Tables:** `find_tables(clip=user_rect, strategy="lines")` then `extract()`. Unclipped CAD → `paused` (`table_clip_required`). After scan OCR, `strategy="text"` (Tesseract does not rebuild grid lines).
3. **OCR (optional):** only if clip is wordless / `U+FFFD` / user asked / stroke-only text. Pixmap **the clip** at 200–300 dpi, `alpha=False`. Prefer `pdfocr_tobytes(language="vie+eng", tessdata=…)`. Do not call default `get_textpage_ocr(language="eng", dpi=72)` (no clip, wrong lang, too coarse). Official: Tesseract does not read vector line-art — rasterize SHX first. Output is a proposal.
4. **Health + envelopes:** see below. Same five-key ops envelope. AGY calls real MCP tools on this server; no nested MCP.

## Alternatives considered

| Recommended | Alternative | When |
|-------------|-------------|------|
| pymupdf text + `find_tables(clip)` | Second PDF library | Never in v1.1 |
| Host Tesseract via pymupdf | `pytesseract` | Duplicate engine + Pillow. Skip |
| Host Tesseract | Cloud OCR | Out of scope |
| Clip pixmap OCR | Full-page `get_textpage_ocr` | No `clip`; wrong default dpi/lang |
| Clip + `extract()` | `pymupdf_layout` / other OCR pip stacks | **Not now.** Availability/Windows packaging/accuracy unverified here. Only if the bounded benchmark below fails |

Heavier OCR stacks (RapidOCR, PaddleOCR, EasyOCR, Windows.Media.Ocr) were **not** installed or scored. Do not pick one from docs. If Tesseract-on-clip fails the milestone benchmark, run that bake-off locally, offline, on the frozen approved clips — do not expand research first.

## What NOT to use

| Avoid | Why | Instead |
|-------|-----|---------|
| New pip OCR/layout in v1.1 | Not required for the APIs we already have | Host Tesseract if scans appear |
| pandas / `to_pandas()` | Extra dep; floats | `extract()` + Decimal |
| opencv / Pillow | pixmap PNG already works | pymupdf |
| Nested OCR MCP | AGY must use KCS tools | `kcs_mcp` → `kcs_core` |
| `_Chuan.xlsx` or raw `find_tables` as truth | Name ≠ authority; page-frames | Human confirm + discrepancy ledger |
| Silent `eng` @ 72 dpi | Drops Vietnamese; coarse | `vie+eng`, 200–300 dpi, explicit tessdata |
| Blurry/warped camera images | Out of v1.1 | Refuse; ask vector PDF or clear scan |
| mcp 2.x | Unverified on AGY | Keep `<2` |

## Stack patterns by variant

**Vector words in clip (56/57 BVTC pages):** no OCR. Clip → texttrace/tables → confirm.

**Clear scan / zero words:** `health.ocr_ready` or `blocked` with install steps. Clip pixmap → `vie+eng` → confirm.

**SHX / stroke text:** rasterize clip, then OCR. Do not OCR the drawing list.

**Blurry/distorted:** `source_insufficient`.

**AGY:** same ops as CLI; discover via MCP `list_tools`.

## Version compatibility

| A | With | Notes |
|---|------|-------|
| pymupdf 1.28.2 | Python 3.12 venv | Matches pin and PyPI |
| pymupdf OCR | Tesseract 5 + tessdata dir | **Unverified on this PC** until installed |
| `find_tables` | rotation 270 sample | Library temporarily sets rotation 0; store raw and unrotated bboxes |
| mcp 1.29.1 | pin `<2` | Still FastMCP 1.x |

## AGY health checks and failure messages

Add `health` (MCP + `kcs health`). Do not open drawings or Excel.

| Field | Pass |
|-------|------|
| `pymupdf` | 1.28.x locked |
| `vector_ready` | pymupdf imports |
| `tessdata` | explicit existing dir |
| `langs` | `vie` and `eng` |
| `ocr_ready` | tessdata + both langs |

`status`: `ok` / `error` / `paused` / `blocked` (exit 2 for paused/blocked).

| Condition | status | Stable message |
|-----------|--------|----------------|
| OCR asked, no Tesseract/tessdata | `blocked` | `ocr_unavailable: Tesseract/tessdata missing. Vector extract only. Install Tesseract 5 x64 + vie+eng traineddata, set TESSDATA_PREFIX, re-run health.` |
| tessdata, no `vie` | `blocked` | `ocr_lang_missing: vie.traineddata not in tessdata. English-only OCR is refused.` |
| Unclipped CAD tables | `paused` | `table_clip_required: page-wide tables include the title block. Mark a region.` |
| Wordless clip, OCR off | `paused` | `ocr_needed: no vector text in clip. Confirm OCR or supply a vector PDF.` |
| Blurry/distorted | `blocked` | `source_insufficient: v1.1 accepts vector PDF or clear scans only.` |
| `_Chuan.xlsx` as expected totals | `error` | `not_golden: Chuan workbook is not approved truth.` |
| reviewer missing / `human` | `error` | existing D-14 strings |

Never silently OCR.

## Minimum code changes

Keep `src/kcs_core/pdfimg.py`. No second kernel.

| Change | Where |
|--------|-------|
| Clip text/texttrace proposals | pdfimg + `op_pdf_*` + MCP tools |
| Clip `find_tables` → JSON | same |
| Optional clip pixmap OCR behind `ocr_ready` | same |
| `health` | `ops` + `kcs_mcp.server` |
| New XLSX under the run dir | openpyxl |
| No `uv add` | pyproject |

## Bounded local benchmark (in-milestone, not more stack research)

Unverified: Tesseract Windows install layout on this PC; `vie` accuracy on culvert scans/rebar; whether clipped `find_tables` matches approved grids.

**Do not delay the milestone to survey engines.** Ship vector+clip+optional Tesseract. If, on a frozen local set of **engineer-approved** clips (no upload), pre-confirm digit/unit/cell error or coverage misses the gate, then and only then compare Tesseract `vie+eng` @ 300 dpi vs one offline ONNX candidate on those same clips. Report extract-vs-confirm separately. No accuracy % in this document.

## Sources

Installed facts: local import/probe 2026-09-08 (HIGH). Docs claims: official pymupdf 1.28.2 pages (MEDIUM; GSD `classify-confidence` for webfetch is LOW even `--verified` — claims kept only where they match installed source).

- Local: pymupdf 1.28.2, mcp 1.29.1, openpyxl 3.1.5, pywin32 312; OCR RuntimeError quoted; PDF counts above. `pyproject.toml`, `uv.lock`, `pdfimg.py`, `kcs_mcp/server.py`, `ops.py` envelope.
- Installed `pymupdf/utils.py` — `get_textpage_ocr(language="eng", dpi=72, full=False)`, no clip, `remove_rotation` on partial.
- Installed `Pixmap.pdfocr_tobytes` — default `language="eng"`, needs tessdata.
- Installed `table.py` — `clip`, `extract()`, `to_pandas` needs pandas.
- Docs through 1.28.2: [OCR recipe](https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html), [install OCR](https://pymupdf.readthedocs.io/en/latest/installation.html), [find_tables](https://pymupdf.readthedocs.io/en/latest/page.html), [text formats](https://pymupdf.readthedocs.io/en/latest/app1.html), [get_texttrace / get_tessdata](https://pymupdf.readthedocs.io/en/latest/functions.html).
- PyPI pymupdf 1.28.2 — https://pypi.org/pypi/pymupdf/1.28.2/json — 2026-08-06, dual AGPL/commercial.
- Tesseract installer name/date: https://github.com/UB-Mannheim/tesseract/wiki — **not executed here**.
- Tesseract / tessdata Apache-2.0; `vie.traineddata` exists at https://github.com/tesseract-ocr/tessdata/blob/main/vie.traineddata.
- Apache 2.0: https://www.apache.org/licenses/LICENSE-2.0.

**Not measured:** any character/digit/table accuracy.

---
*Stack research for: KCS Tool v1.1 culvert quantities & verified PDFs*
*Researched: 2026-09-08*
