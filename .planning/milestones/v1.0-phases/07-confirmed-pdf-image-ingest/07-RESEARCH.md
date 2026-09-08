# Phase 7: Confirmed PDF/Image Ingest - Research

**Researched:** 2026-09-05
**Domain:** Human-confirmed vector-PDF and raster-image cross-section ingest feeding the existing K95/K98 Shapely/Decimal area + AEA core
**Confidence:** HIGH for codebase contracts and installed-stack behavior (read/probed this session); MEDIUM for PyMuPDF doc citations; LOW for web-search synthesis (corroboration only)

## Summary

Phase 7 is an **adapter + checkpoint** phase, not a new calculation phase. Every numeric behavior already exists: `compute_section_areas()` produces per-kind areas from confirmed summaries (`src/kcs_core/area.py`), and `compute_aea()` produces full-precision AEA over any per-station series (`src/kcs_core/calc.py`). The reconcile module already proves the adapter shape: `_remaining_table()` packs computed rows into a `TabularTable` and hands it to `compute_aea` so "compute_aea owns interval math and report rounding (QTY-02 reuse; no second volume formula)" `[VERIFIED: src/kcs_core/reconcile.py:248-272]`. Phase 7's real work is: (1) PyMuPDF page/region/station/path extraction as *proposals*, (2) a confirmed, content-hashed calibration (H/V anchors, tim, datum) that maps page/image coordinates into the engineering frame the area engine already consumes, (3) a two-step approval sequence with explicit reviewer provenance, and (4) a thin confirmed-section-area-to-AEA bridge using the `_remaining_table` precedent.

PyMuPDF 1.28.2 is already installed in the project env and its exact API behavior was probed end to end this session: `get_drawings()` returns path dicts with `('l'|'c'|'re'|'qu', Point...)` items; `get_text('words')` returns `(x0,y0,x1,y1,word,block,line,word_no)`; `get_pixmap(matrix=Matrix(z,z), alpha=False).tobytes('png')` renders; a raster image opens as a one-page document (`pymupdf.open(stream=..., filetype='png')`) with zero drawings and zero words; and the page coordinate space is points with **y increasing downward** — MuPDF docs: "Units are in points, where 72 points is 1 inch" `[CITED: pymupdf.readthedocs.io/en/latest/rect.html]`. The decisive trap verified by probe: an image opened as a document reports `page.rect` in points = **pixels x 72/96** (a 96-dpi assumption), so pixel counts and page coordinates differ by exactly 4/3. All anchors, picks, and overlays must live in ONE declared page space, recorded in calibration evidence.

**Primary recommendation:** Build one new core module (`src/kcs_core/pdfimg.py`, name is discretionary) that proposes pages/regions/stations/paths, validates and content-hashes calibration, normalizes picked geometry into engineering `(offset, elev)` Decimal coordinates, and reuses `compute_section_areas`/`compute_aea` unchanged behind new `op_pdf_*` shared operations with two approval steps (calibration, then geometry) carrying explicit reviewer provenance. Promote `pymupdf` from the dev dependency group to runtime dependencies. Generate Phase 7 test fixtures synthetically with PyMuPDF (AutoCAD-free); reserve the D-16 DWG-derived paired exercise for UAT with a work-copy host sequence.

## User Constraints (from CONTEXT.md)

### Locked Decisions (verbatim from 07-CONTEXT.md)

### Pages, section regions, and station identity
- **D-01:** Begin PDF selection with a page list and thumbnails. The user chooses the relevant pages before geometry extraction; do not extract geometry from the entire document by default or introduce automatic page classification as the primary flow.
- **D-02:** The user explicitly identifies a rectangular region for each section on the selected page/preview. Show the region back for confirmation and retain enough of the drawing to identify its lines, tim, and reference marks. Do not automatically partition pages into sections based on guessed layout.
- **D-03:** Use existing PDF text labels only as proposed station identity. The user confirms or corrects the label-to-region association; when a scan has no extractable text, the user supplies the station. Reuse station normalization while retaining the original display string. Do not add OCR merely to manufacture a station label.
- **D-04:** When several pages/images contain the same canonical station, present the candidates and require the user to choose one primary geometry source for the current calculation. Other candidates remain traceable references, not additional contributions. Never silently merge or average geometry from competing versions.

### Calibration, tim, and elevation evidence
- **D-05:** Capture calibration through marked dimensions: two image/page points with a known real horizontal distance, and two points with a known real elevation difference. Derive and show horizontal and vertical scales separately for review; neither pixels, PDF points, page size, nor DPI are engineering metres by default.
- **D-06:** The user directly marks the tim and an elevation-datum line/point on the image, and enters its real elevation. The preview shows the resulting axes, left/right direction, and elevation reference. Do not infer tim from the crop midpoint, envelope midpoint, or design endpoints.
- **D-07:** Calibrate every section region independently with its own horizontal/vertical anchors. Similar appearance or placement on the same page does not authorize sharing a scale. Tim and datum are also section-local.
- **D-08:** A dimension/elevation value that is unreadable on the image may be supplied from another identified document, with the document and page/cell locator retained as evidence alongside the marked anchor. The anchor's position on the actual image must still be identifiable; external numbers do not license guessing a blurred point. Referenced source files follow the inherited identity/hash and read-only contracts.

### Vector picks and raster proposals
- **D-09:** For vector PDFs, render extracted candidate paths with IDs. The user selects IDs and assigns existing/design/as-built/K-boundary roles. Do not rely on PDF stroke color or style to assign authoritative CAD semantics, and do not build an automatic role classifier for the selected flow.
- **D-10:** For raster images, **Antigravity supplies the initial proposed point sequences**. The user reviews, corrects, and confirms them against the original-image overlay. KCS accepts and validates these drafts through its shared operations; it does not embed an OCR/vision provider or automatically vectorize scans. A host-generated proposal is not a human approval and cannot itself authorize computation.
- **D-11:** Allow correction of individual points or segments by adding, deleting, or changing points on the affected line, while retaining other lines. Regenerate the overlay and require a fresh geometry approval for the affected section. An unchanged calibration need not be repeated, but the old geometry token must not authorize corrected coordinates.
- **D-12:** When a logical vector line is split into several paths, let the user select multiple IDs and inspect their ordering and joins as one logical line. Any missing bridge or other topology repair still follows the existing per-location proposal/approval flow. Selecting fragments is not permission to invent connecting geometry.

### Preview, confirmation sequence, and first reference case
- **D-13:** The required review view is an overlay on the original image, accompanied by a parameter/status table. Show selected lines and IDs, tim, marked calibration anchors, H/V scales, elevation reference, role assignments, and unresolved items. Preserve the original drawing beneath the overlay so the user can see tracing errors rather than inspecting only a clean redraw.
- **D-14:** Use two explicit approval steps per section: first station identity plus calibration/tim/datum, then the selected/traced geometry on the calibrated overlay. A line-only edit invalidates the section's geometry approval while leaving unchanged calibration valid. Changing calibration requires renewed calibration and geometry approval for that section, and invalidates dependent quantities/output approvals under the inherited content-hash rules. Proposing content and approving it remain separate operations.
- **D-15:** In Antigravity, the user may enter the reviewer identity once for a run. Display that identity at each approval, allow it to be changed, and pass it explicitly with every approval operation. This is a host interaction convenience, not removal of the shared-core reviewer requirement, Windows-account inference, a generic `human` approval, or permission to approve subsequent steps automatically.
- **D-16:** The first visual/reference exercise uses vector PDF and raster-image versions of selected sections from a **working copy of the existing sample DWG**, compared with the same confirmed reference geometry. Never alter or QSAVE the source DWG. Establish the actual sections and usable anchors during research; do not invent fixture measurements or treat generated imagery as already approved. This controlled paired-source exercise is not proof of accuracy on every real-world scan or distorted photograph.

### Inherited safety and calculation contracts
- Source files remain immutable and hash-guarded; source changes are not resolved by silently accepting a new baseline.
- Missing, low-confidence, unconfirmed, or invalid required geometry never becomes an accepted zero or an approved total. Existing named exceptions and paused/provisional behavior continue; unresolved PDF/image sections themselves remain uncomputed.
- Use the existing area and full-precision Decimal AEA/rounding paths. Preserve explicit source/page/region, transform, line/point, station/component, and approval provenance rather than dropping it at normalization.
- Official approvals retain the Phase 6 summary, canonical payload/hash, reviewer, timestamp, driver, version, and effective/stale history. Existing golden and official-write gates remain applicable.

### Claude's Discretion (verbatim)
- No additional product choices were explicitly delegated. Research/planning may choose the smallest implementation details consistent with the decisions above: module/helper names, CLI/MCP operation names, JSON shapes, stable path/point IDs, artifact filenames, and thumbnail/overlay layout.
- Use existing local dependencies and shared operation/approval patterns. The page/point selection contract must be usable from CLI/MCP and Antigravity without introducing a separate interactive web application or in-core AI service.
- Choose coordinate-frame representation and transformation bookkeeping, provided original page/image coordinates, crop/render orientation, real anchors, and the effective transform are explicit and auditable. Derive validation/approximation policy from evidence; do not invent trusted scale defaults, silently smooth traces, or certify unsupported distorted inputs.
- Choose the minimal approved-section-area-to-AEA adapter and calibration-aware audit extensions. Reuse current calculation functions rather than taking a new numeric path or assuming missing adapters already exist.

### Deferred Ideas (OUT OF SCOPE)
- None — discussion stayed within phase scope. Broader real-world PDF/image hardening remains distinct from the controlled first reference exercise and is already identified as `PDF-01` in `.planning/REQUIREMENTS.md`.

## Project Constraints (from CLAUDE.md)

Directives from `.claude/CLAUDE.md` that bind this phase:

- **Stack lock:** Python 3.12 (`>=3.10,<3.14`), PyMuPDF for PDF extraction/rendering, shapely 2.1.2 exact-pin, Decimal quantities, openpyxl read-only for spreadsheets. PyMuPDF pixmaps write PNG without Pillow.
- **Host/core split:** Core never opens `.dwg` or drives AutoCAD/Excel; AutoCAD MCP is the DWG host; **no nested MCP** — Antigravity orchestrates hosts; kcs MCP exposes typed tools over `kcs_core.ops` only.
- **No OCR/vision in core:** PyMuPDF text is a proposal; raster point sequences come from the Antigravity host as untrusted drafts; never auto-vectorize scans; human confirmation is mandatory before compute (CP-02).
- **Sources read-only:** all outputs (thumbnails, overlays, JSON) are new artifacts under the run directory; source DWG/PDF/images hash-guarded, never re-baselined.
- **Quantities:** Decimal strings in JSON; builtin `round()` and float `==` forbidden; report-cell rounding only via GoldenProfile (2 dp, ROUND_HALF_UP).
- **GSD workflow:** no direct repo edits outside a GSD workflow; `PYTHONUTF8=1` for Vietnamese paths/sheets.
- **Do NOT use:** openpyxl `save()` on KCS templates, nested MCP, pandas, in-core OCR (Tesseract/OpenCV), ReportLab/HTML-to-PDF, web app/FastAPI/Docker, `ezdxf.addons.odafc`, Civil 3D volume APIs.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Page list + thumbnails (D-01) | API/Backend (kcs_core pdfimg + ops) | CLI/MCP present paths | Pure file parsing + rendering; host Antigravity only displays PNG artifacts |
| Section region marking + station proposal (D-02, D-03) | API/Backend | Antigravity host (marks/enters via MCP/CLI) | Region is user input validated in core; station normalization is `parse_station` |
| Calibration anchors -> H/V scales, tim, datum (D-05..D-07) | API/Backend | — | Deterministic Decimal math; must be identical from CLI/MCP |
| Vector path candidates + raster point drafts (D-09, D-10) | API/Backend | Antigravity (supplies raster drafts only) | Core extracts/validates; host may propose, never approve |
| Overlay preview PNG (D-13) | API/Backend | Antigravity (renders artifact) | PyMuPDF draw-on-copy + pixmap; no web tier exists |
| Two-step approvals + reviewer provenance (D-14, D-15) | API/Backend | — | Content-hashed tokens in run-dir ledgers; both drivers enforce |
| Area + AEA volume kinds (success criterion 3) | API/Backend (existing area.py/calc.py) | — | One kernel; PDF path only feeds it |
| Source immutability + hash guard | API/Backend (existing run.py) | — | `_SUPPORTED_SUFFIXES` extension needed |

There is no browser/CDN/DB tier in this product; "Frontend" is Antigravity rendering JSON + PNG artifacts returned in envelopes.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-05 | User can ingest vector PDF or image cross-sections only after confirming scale, alignment (tim), elevation datum, and picked lines; this path may trail the first DWG golden match | PyMuPDF extraction proposal API verified; calibration model (D-05/D-06) and two-step token design; fail-closed gates at `compute_section_areas` (units/token) extended with calibration+geometry gates |
| (criterion 2) | Section stays uncomputed when scale/tim/elevation/line picks are unconfirmed or low-confidence | Existing paused-run machinery: `compute_areas` skips sections without valid tokens; new calibration/geometry tokens must gate the PDF path identically |
| (criterion 3) | Same area and volume kinds from a confirmed PDF/image section as from the DWG path | Bridge: confirmed kind totals -> `TabularTable` -> `compute_aea` (precedent `reconcile._remaining_table`); area kinds computed by the unchanged `_compute_pair`/`_compute_k_region` |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pymupdf | **1.28.2** (`>=1.28.2,<2`) | PDF page render (thumbnails, overlays), `get_drawings()` vector paths, `get_text('words')` label proposals, raster image opened as one-page document | Already pinned in `uv.lock` and the dev group; installed in the project venv; API probed this session |
| shapely | **2.1.2** (pinned) | Area engine via existing `area.py` (`polygonize`, `is_valid`, `unary_union`) — reused unchanged | Locked project stack; PDF path adds no geometry calls of its own |
| decimal.Decimal | stdlib | Calibration scales/transforms and every quantity | Locked: builtin `round()` and float `==` are forbidden |
| ezdxf | **1.4.4** | Only the pre-existing DXF path; NOT used for PDF/image | Not touched by this phase |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| hashlib (via existing `run.py`) | stdlib | sha256 identity of PDF/image sources and calibration/geometry payload hashes | Always (existing `sha256_file`) |
| json/pathlib (existing `result.py` writers) | stdlib | Persist proposals, calibration JSON, artifacts under run dir | Always |
| pytest | **9.1.1** | Unit tests incl. in-test synthetic PDF fixture generation | Wave 0 |

**No new packages.** The only dependency change is moving `pymupdf` from `[dependency-groups] dev` to `dependencies` (it is a runtime requirement of the ingest path).

**Version verification:** `uv.lock` records `pymupdf 1.28.2` (`>=1.28.2,<2`) `[VERIFIED: uv.lock:817-819,423]`; installed in the venv and imported successfully on Python 3.12.10 `[VERIFIED: local probe 2026-09-05]`; PyPI publish date of 1.28.2 is 2026-08-06 `[VERIFIED: package-legitimacy seam]`.

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyMuPDF `get_drawings()` + user ID picks | pypdf/pdfminer/pdfplumber | Weak vector path access (project CLAUDE.md); rejected |
| PyMuPDF pixmap for raster ingest | Pillow/PIL image reading | Pillow not needed (CLAUDE.md: pixmaps write PNG without it); one image stack only |
| Overlay via PyMuPDF draw-on-copy | Pillow compositing on pixels | Draw-on-copy keeps vector precision and re-render fidelity; avoids re-adding Pillow |
| Antigravity-proposed raster points (D-10) | In-core Tesseract/OpenCV vectorization | Explicitly out of scope (AF-01, PROJECT.md); host drafts + human confirm only |
| `cluster_drawings()` auto section partition | User-marked rectangle (D-02) | Clustering is a proposal aid at most; D-02 forbids automatic partition as the primary flow |

**Installation:**
```bash
# edit pyproject.toml: move "pymupdf>=1.28.2,<2" from [dependency-groups] dev to [project] dependencies
uv lock && uv sync
```

## Package Legitimacy Audit

> Seam `package-legitimacy check --ecosystem pypi pymupdf` returned:

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| pymupdf | PyPI | release 2026-08-06 | unknown to seam | github.com/pymupdf/pymupdf | [SUS] ("too-new", "unknown-downloads") | Flagged — planner inserts `checkpoint:human-verify` before the pyproject dependency-group move |

`pymupdf` [WARNING: flagged as suspicious — verify before using.] Mitigating context, all verified this session: the official Artifex repo is recorded by the seam itself, the exact version 1.28.2 is already pinned in this project's `uv.lock` and installed in its venv, and the stack is locked by project CLAUDE.md. The seam's SUS reasons are heuristics (latest-release recency + missing download stats), not evidence of impersonation. **No new package is introduced** — the human-verify checkpoint covers only promoting the existing pinned dependency into runtime dependencies.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** pymupdf (mitigated as above; checkpoint before the dependency-group move)

## Architecture Patterns

### System Architecture Diagram

```
Source PDF / raster image (read-only, sha256 in run.json)
      │  op_pdf_pages: pymupdf.open → page list + thumbnail PNGs (run/pdf/thumbs/)
      ▼
User selects pages ──► user marks section rectangle(s) (D-02)
      │  op_pdf_regions: region stored + preview PNG showing crop context
      ▼
Station proposal: get_text('words') labels near region → parse_station (D-03)
      │  user confirms/corrects; no-text scans: user supplies station
      ▼
Calibration marks (D-05/D-06/D-07): 2 H anchors + real distance, 2 V anchors + Δelev,
tim mark + direction, datum mark + real elevation  ──►  Decimal s_h, s_v
      │  op_pdf_calibration_propose → axes/scales overlay PNG + parameter table
      ▼  op_pdf_calibration_approve(reviewer, driver)  [D-14 step 1: content-bound token]
      │
      ├── vector PDF: get_drawings() candidate paths with IDs ──► user selects IDs + roles (D-09, D-12)
      └── raster:    Antigravity point sequences registered as UNTRUSTED drafts (D-10)
      │  (D-11) point/segment edits → new overlay, geometry token invalidated, calibration kept
      ▼
Normalize picked geometry → engineering (offset, elev) via confirmed transform (Decimal strings)
      │  op_pdf_geometry_propose: overlay PNG on ORIGINAL page + status table (D-13)
      ▼  op_pdf_geometry_approve(reviewer, driver)  [D-14 step 2: full-summary content hash]
      ▼
compute_section_areas (EXISTING area.py, unchanged) → existing-design / existing-asbuilt /
design-asbuilt / k95 / k98 kinds
      ▼
Volume bridge (NEW, thin): confirmed kind totals → TabularTable → compute_aea (EXISTING calc.py)
      ▼
audit.py projection EXTENDED: source page/region, anchors, scales, transform, raster-draft evidence
```

Primary trace: read-only source → pages → region → station → calibration approval → picks/drafts → geometry approval → areas → AEA. Unconfirmed at any step ⇒ section stays uncomputed (paused), never a zero.

### Recommended Project Structure
```
src/kcs_core/
├── pdfimg.py          # NEW: PyMuPDF page/region/paths/text extraction, calibration
│                      #   derivation/validation, overlay rendering, summary normalization
├── ops.py             # EXTEND: op_pdf_* envelopes (extraction, proposals, approvals, areas, volume)
├── area.py / calc.py  # UNCHANGED numeric kernel (reuse; no second kernel)
├── audit.py           # EXTEND: LEDGERS/_decision_key + geometry projection for calibration evidence
src/kcs_cli/main.py    # EXTEND: thin argparse commands calling the same op_pdf_*
src/kcs_mcp/server.py  # EXTEND: one typed tool per new op (06-CONTEXT D-09)
tests/
├── test_pdf_ingest.py      # Wave 0
├── test_pdf_calibration.py # Wave 0
├── test_pdf_geometry.py    # Wave 0
└── test_pdf_volume.py      # Wave 0
```

### Pattern 1: Extraction is a proposal, confirmation is a token (D-09/D-10/D-14)
**What:** Everything PyMuPDF or Antigravity produces is a *proposal* artifact (candidate IDs, station suggestion, raster point draft). Compute is licensed only by content-hashed approval tokens, in two steps.
**When to use:** Every PDF/image section.
**Example:** the existing pattern to mirror — `op_repair_propose` returns the D-11 triple (`summary`, `canonical_payload`, `payload_hash`) and a separate approve op appends the token (`[VERIFIED: src/kcs_core/ops.py:139-146, 343-387]`).

### Pattern 2: Calibration as derived, validated, content-hashed evidence (D-05/D-06/D-07)
**What:** From two H anchors + real distance and two V anchors + real Δelevation, derive `s_h`, `s_v` in Decimal; tim mark + left/right direction + datum elevation complete the frame. All marks stay in the declared page space; the transform is stored with the summary.
```python
# s_h = real_distance / page_dist(a_h1, a_h2); s_v = real_delev / |a_v1.y - a_v2.y|
# NOTE the y-flip: PyMuPDF page y grows DOWNWARD, elevation grows UPWARD.
# engineering offset = s_h * (x - x_tim);  elevation = elev_datum + s_v * (y_datum - y)
# Page-space dist with Decimal: sqrt((x1-x2)^2 + (y1-y2)^2) exactly like geometry._distance
# [VERIFIED: src/kcs_core/geometry.py:252-256 _distance uses Decimal arithmetic]
```
**When to use:** per section region, independently (D-07); an external document may supply an unreadable *number* (D-08) but the anchor mark is still required on the image.
**Validation to enforce:** positive non-zero scales, anchors inside the section region, distinct anchor points, Decimal-convertible numerics — fail closed into the error envelope, never default a scale (CONTEXT: "do not invent trusted scale defaults").

### Pattern 3: Two approval steps with two hashes (D-11/D-14)
**What:** Calibration approval binds `summary_hash` of the calibration payload; geometry approval binds the full summary hash (calibration block included). A line-only edit changes only the full-summary hash → geometry token stale, calibration token still valid. A calibration change invalidates both.
**Why this works with existing machinery:** `token_valid()` checks `approved is True and summary_hash(summary) == token.summary_hash` (`[VERIFIED: src/kcs_core/profile.py:118-124]`), and `compute_areas` treats a section without a matching last-approved token as paused (`[VERIFIED: src/kcs_core/area.py:330-337]`). Store `calibration` + `calibration_hash` inside the summary so both gates are content-bound and audit-visible.
**Ledger choice (discretion):** either gate-tagged rows in `approvals.json` or a new ledger (precedent: `remaining_approvals.json` exists "so confirm tokens stay valid" `[VERIFIED: src/kcs_core/result.py:255-258]`). Either way, `audit.py` `LEDGERS` and `_decision_key` must be extended — they are a fixed tuple today: `LEDGERS = ("approvals", "remaining_approvals", "lift_approvals", "dossier_approvals")` `[VERIFIED: src/kcs_core/audit.py:20]`.

### Pattern 4: Volume parity via the `_remaining_table` adapter precedent (success criterion 3)
**What:** Pack confirmed per-kind section totals into a `TabularTable` (station + series columns) and call `compute_aea(start, end, series=[...])`. Interval math, interpolation, and report rounding stay in `calc.py`.
```python
# Precedent [VERIFIED: src/kcs_core/reconcile.py:248-272]:
# mapping = TabularMapping(sheet=None, station_col="station",
#     areas=[SeriesMapping("remaining_before_current", "remaining_before_current"), ...])
# table_rows = [TableRow(r.station, {...areas...}, {}) for r in rows]
# then compute_aea(table, start, end, series=[...])  -> write via a volume writer
```
**Fail-closed note:** `compute_aea` raises on any selected series missing an area at any partition station (`station {m} {a}: missing area`), on reversed/equal bounds, and on extrapolation — so a mixed/partial range fails closed exactly like the DWG path `[VERIFIED: src/kcs_core/calc.py:81-114,163-170]`.

### Pattern 5: Render overlays by drawing on a COPY, never the source (D-13)
**What:** Open the source PDF, copy to a new run-local document (or `pymupdf.open()` + `insert_pdf`), draw overlay vectors (`page.new_shape()` / `draw_line` / `draw_circle` / `finish` / `commit(overlay=True)`), then `get_pixmap(matrix=...)` → PNG artifact. For raster sources, overlay on a re-render of the original page so the original pixels stay beneath the overlay (D-13). Probed: a drawn line round-trips through save + `get_drawings` as `('l', Point(10,10), Point(200,100))` `[VERIFIED: local probe 1.28.2]`; docs list the same Shape API `[CITED: pymupdf.readthedocs.io/en/latest/recipes-drawing-and-graphics.html]`.

### Anti-Patterns to Avoid
- **Storing anchors/picks in different spaces:** thumbnail pixels vs page points vs image-doc points. One declared page space per source; record `page.rect` and (for raster) the pixel/point factor in calibration evidence.
- **Sharing calibration between regions on one page:** D-07 forbids it; every region gets its own anchors/tim/datum.
- **Auto-assigning roles from stroke color/style:** D-09 forbids; stroke `color` in `get_drawings` output is display metadata only.
- **Silent geometry repair or smoothing on traces:** inherited contract; repairs go through the existing per-location propose/approve flow (D-12).
- **Hardcoding `reviewer="human"`:** forbidden on official gates; ops refuses it explicitly.
- **Auto-partitioning pages into sections:** D-02; `cluster_drawings()` may at most *suggest*, never drive.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF rendering, path extraction, text rects | Raster/vector parsers | PyMuPDF `get_pixmap`, `get_drawings`, `get_text('words')` | Verified in-stack; reconstruction subtleties already handled |
| Overlay drawing | Pixel manipulation loops | PyMuPDF Shape/`draw_*` on a doc copy + re-render | Vector-precise, no Pillow |
| Area of confirmed sections | New polygon math | `area.compute_section_areas` / `_build_kind_geometry` (validity gates, lobes, exceptions) | Existing GEO-01/GEO-02 behavior must not fork |
| AEA volumes | Second volume formula | `calc.compute_aea` via the reconcile adapter precedent | One kernel (RUN-01); golden rounding parity preserved |
| Approval token binding | New hash scheme | `profile.summary_hash` + `token_valid` + `write_*_approvals` ledgers | Established content-hash contract, audit-classifiable |
| Station identity | PDF-specific parser | `station.parse_station` (grammar: Km-plus / Km-compact / bare-compact / bare-ambiguous / bare-int / peg) | D-03 explicitly reuses it; original display string preserved |
| Source identity | New hashing | `run.sha256_file` + `verify_sources` | Hash-guard + tamper lock already enforced |
| CLI/MCP surface | New rendering paths | `ops.op_*` envelope + typed FastMCP tools | D-10 06-CONTEXT: CLI renders envelope, MCP serializes it |

**Key insight:** the only genuinely new numeric code in this phase is calibration derivation/validation and the Decimal transform of picked points. Everything downstream already exists and is golden-tested.

## Common Pitfalls

### Pitfall 1: Page space ≠ engineering metres — and raster page space ≠ pixels
**What goes wrong:** Areas off by orders of magnitude; overlay marks land offset from picks.
**Why:** Page coordinates are points (72/inch), y grows downward `[CITED: pymupdf.readthedocs.io/en/latest/rect.html]`. Probe-verified trap: a PNG opened as a document reports `page.rect = (315.75, 223.5)` for a 421×297-px image — **pixels × 72/96** (96-dpi assumption) `[VERIFIED: local probe pymupdf 1.28.2]`. A pixmap rendered with `Matrix(z,z)` has `pix.width = page_width × z` pixels, again a different space.
**How to avoid:** Declare one canonical page space per source (the space `get_drawings`/`get_text('words')` return), store all marks in it, record the raster pixel/point factor in evidence, and derive engineering metres ONLY from confirmed anchors (D-05). The sample `plot.log` already proves page scale is not model scale (`1:0.213993` and `1:0.19538` in one file) `[CITED: .planning/research/PITFALLS.md Pitfall 1/11]`.

### Pitfall 2: get_drawings returns everything, including clutter and hidden paths
**What goes wrong:** Grid lines, borders, dimension leaders, hatching flood the candidate list; docs warn reconstruction "is not perfect" and `get_drawings()` "will always return all paths" (ignoring hide instructions) `[CITED: recipes-drawing-and-graphics.html]`.
**How to avoid:** Expect a large candidate set; render candidates with IDs (D-09) and let the user filter; a user rectangle bounds extraction (D-02). Probe: one drawn line + circle produced one path dict with `items [('l',...), ('c',...4 Points...)]`, `rect`, `color`, `type='s'` `[VERIFIED: local probe]`.

### Pitfall 3: Text-to-section association is unreliable
**What goes wrong:** Word order is positional, not logical; a nearby `Km30+620` word may belong to a neighbor or dimension text.
**How to avoid:** `get_text('words')` yields `(x0,y0,x1,y1,word,block,line,word_no)` in page points `[VERIFIED: local probe]`; use distance-from-region as *proposal* evidence only — D-03 requires user confirmation of the label→region association, and scans with zero words get a user-entered station (probe: raster doc returned 0 words).

### Pitfall 4: Curved ('c') items must become polylines with a documented policy
**What goes wrong:** Silent approximation or silent smoothing violates the inherited "never silently smooth" contract; circles arrive as ≥4 Béziers `[CITED: recipes-drawing-and-graphics.html]`.
**How to avoid:** Fixed subdivision count (e.g. per-segment flattening with a named constant like the existing `ARC_SAGITTA` precedent `[VERIFIED: src/kcs_core/cad.py:56-59]`), the policy recorded in the summary/audit; no smoothing of user-picked points ever.

### Pitfall 5: Decimal conversion of page floats
**What goes wrong:** `Decimal(0.1)`-style binary contamination or float `==` comparisons.
**How to avoid:** `Decimal(str(x))` everywhere, exactly as `cad.py` does for DXF coordinates `[VERIFIED: src/kcs_core/cad.py:82,96-98]`; distances via the existing Decimal `sqrt` helper.

### Pitfall 6: section_id collision between DWG and PDF sections of the same station
**What goes wrong:** `discover` builds `section_id=f"sec-{st.canonical_id}"` (`[VERIFIED: src/kcs_core/geometry.py:139]`); a PDF section for the same station would collide on `summaries/{sid}.json` and trip the duplicate-handle guard in `compute_section_areas` (`source handle ... appears in multiple confirmed summaries` `[VERIFIED: src/kcs_core/area.py:261-271]`).
**How to avoid:** Source-qualified section IDs for PDF/image sections; D-04 primary/reference selection maps to the existing `sections.json` excluded flag — `_discovered_sections` filters `sec.get("excluded")` `[VERIFIED: src/kcs_core/area.py:100]` — so non-primary candidates persist as traceable references without entering compute.

### Pitfall 7: Legacy hardcoded reviewer on the confirm path
**What goes wrong:** `confirm_section` still writes `ApprovalToken(..., reviewer="human")` `[VERIFIED: src/kcs_core/profile.py:264-270]`, and `_official_reviewer_error` refuses the literal `"human"` on official gates `[VERIFIED: src/kcs_core/ops.py:123-136]`.
**How to avoid:** New PDF/image approval ops must accept an explicit reviewer (D-15: entered once per run in Antigravity, displayed at each approval, passed explicitly) and persist `official_provenance` (timestamp, driver, core_version, gate, action, summary, payload, reviewer) `[VERIFIED: src/kcs_core/profile.py:93-115]`.

### Pitfall 8: Audit projection is explicit — new fields do not flow automatically
**What goes wrong:** `audit._geometry` projects named fields only (`section_id, station, roles, closures, lobes, repairs, entities[handle/dxftype/points], kinds`) `[VERIFIED: src/kcs_core/audit.py:155-201]`; calibration/page/transform/raster-draft evidence would silently vanish.
**How to avoid:** Extend the projection deliberately (07-CONTEXT gap list), and extend `LEDGERS`/`_decision_key` for the new approval gates so classification yields `effective/superseded/rejected/stale` correctly.

### Pitfall 9: Dependency placement — pymupdf is dev-only today
**What goes wrong:** A deployed/runtime-only install lacks PyMuPDF.
**How to avoid:** `[VERIFIED: pyproject.toml:46-49]` `dev = ["pymupdf>=1.28.2,<2"]` — move to `[project] dependencies` and `uv lock && uv sync`.

### Pitfall 10: op_volume consumes tabular.json only
**What goes wrong:** `op_volume` calls `load_tabular(run_dir)` — a PDF/image run with no tabular ingest cannot produce volumes through it `[VERIFIED: src/kcs_core/ops.py:268-277]`.
**How to avoid:** A new bridge op building the TabularTable from confirmed section areas (Pattern 4), writing its own volume artifact, and extending the audit AEA-step reader if a new filename is chosen (`_aea_steps` reads `volume.json` and `remaining_volume.json` only `[VERIFIED: src/kcs_core/audit.py:48-76]`).

### Pitfall 11: Golden gate assumes tabular data exists
**What goes wrong:** `verify_golden` raises `GoldenGateError("no tabular.json ...")` fail-closed `[VERIFIED: src/kcs_core/golden_gate.py:243-251]`, and accepted-audit requires a fresh passing both-fixture verify `[VERIFIED: src/kcs_core/audit.py:298-327]` — a PDF/image-only run can never satisfy the current acceptance condition.
**How to avoid:** Do NOT loosen the golden gate. Surface this as a planning decision (see Open Questions 2): PDF/image-only runs keep `audit-DRAFT.json` unless the planner adds an explicit, separately-named acceptance condition for the phase-7 parity exercise.

### Pitfall 12: Registration gate rejects images
**What goes wrong:** `start_run` accepts only `_SUPPORTED_SUFFIXES = {"dwg", "xlsm", "pdf", "xlsx", "csv"}` `[VERIFIED: src/kcs_core/run.py:16]` — PNG/JPG/TIFF sources are refused today.
**How to avoid:** Extend the allowlist for image suffixes; hashes work unchanged (`sha256_file` is type-agnostic).

## Code Examples

All snippets verified against the installed stack (`pymupdf 1.28.2`, Python 3.12.10, `uv run`) this session unless noted.

### Extract candidate paths from a page (vector PDF)
```python
# Probe output: paths[0]['items'][:2] -> ('l', Point(10,10), Point(200,100)),
#               ('c', Point(80,50), Point(80,61.05), Point(88.95,70), Point(100,70))
#               rect Rect(10,10,200,100), color (1.0,0.0,0.0), type 's'
import pymupdf
doc = pymupdf.open(source_path)          # PDF; also opens PNG/JPG/TIFF as 1-page docs
page = doc[page_no]
paths = page.get_drawings()              # list of dicts: items/color/fill/width/rect/...
words = page.get_text("words")           # (x0,y0,x1,y1,word,block,line,word_no) in points
```

### Thumbnail + overlay on a copy, source untouched
```python
import pymupdf
zoom = 0.5
thumb = doc[page_no].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).tobytes("png")

overlay_doc = pymupdf.open(source_path)              # fresh open = untouched source
page = overlay_doc[page_no]
shape = page.new_shape()
shape.draw_line(pymupdf.Point(10, 10), pymupdf.Point(200, 100))
shape.draw_circle(pymupdf.Point(100, 50), 20)
shape.finish(color=(1, 0, 0), width=2)
shape.commit(overlay=True)
png = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).tobytes("png")
# write png under run/pdf/... ; artifact path returned in the op envelope
```

### Raster image as a one-page document (D-10/D-13 raster flow)
```python
# Probe: pymupdf.open(stream=png_bytes, filetype='png') -> 1 page,
#   page.rect (315.75, 223.5) for a 421x297 px image  (pixels * 72/96, 96-dpi assumption)
#   get_drawings() -> [] and get_text("words") -> []  (a scan: no vectors, no text)
imgdoc = pymupdf.open(stream=image_bytes, filetype="png")
page = imgdoc[0]
# All raster marks live in page space (points); record pixel dims + px/pt factor in evidence.
```

### Calibration math in Decimal (mirrors geometry._distance)
```python
from decimal import Decimal
def _distance(p1, p2):  # [VERIFIED: src/kcs_core/geometry.py:252-256]
    dx = Decimal(p1[0]) - Decimal(p2[0]); dy = Decimal(p1[1]) - Decimal(p2[1])
    return (dx * dx + dy * dy).sqrt()

s_h = Decimal(real_distance_m) / _distance(a_h1, a_h2)          # metres per page unit
s_v = Decimal(real_delta_elev) / abs(a_v1.y - a_v2.y)           # independent vertical scale
# engineering: offset = s_h * (x - x_tim); elevation = elev_datum + s_v * (y_datum - y)
# (page y grows downward -> explicit flip; all values Decimal strings in JSON)
```

### Volume bridge (adapter precedent)
```python
# [VERIFIED: src/kcs_core/reconcile.py:248-272] — build a TabularTable from computed rows
# and let compute_aea own interval math + rounding; Phase 7 reuses the same shape with
# confirmed section totals as the series values.
from kcs_core.calc import compute_aea
from kcs_core.tabular import SeriesMapping, TabularMapping, TabularTable, TableRow
mapping = TabularMapping(sheet=None, station_col="station",
    areas=[SeriesMapping("existing-design", "existing-design")])
rows = [TableRow(station, {"existing-design": total}, provenance) for ...]
result = compute_aea(TabularTable(mapping=mapping, rows=rows), start, end, series=["existing-design"])
```

### Synthetic in-test fixture (AutoCAD-free unit tests)
```python
# Build a tiny vector PDF with a known drawing + text in-test (no binary fixture needed):
doc = pymupdf.open(); page = doc.new_page(width=842, height=595)
shape = page.new_shape(); shape.draw_line(...); shape.finish(color=(0,0,0)); shape.commit()
page.insert_text((50, 50), "Km30+620", fontsize=10)
doc.save(path)  # then assert extraction + calibration + area on known coordinates
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `import fitz` | `import pymupdf` (probe-verified on 1.28.2; upstream docs use the new namespace) | 1.24+ | Use `import pymupdf` in new code |
| `page.get_drawings()` as experimental | Stable API returning path dicts with `items ('l','c','re','qu')` | 1.18.0+ `[CITED: recipes-drawing-and-graphics.html]` | Safe to build the vector flow on |
| `fitz.open(...)` polymorphic input | `pymupdf.open(filename | pathlib.Path | bytes stream)`; type from content; images open as docs | current 1.28 | Raster ingest needs no Pillow |
| PyMuPDF coordinates bottom-up (raw PDF) | Top-left origin, y downward, points | documented in Rect chapter `[CITED: rect.html]` | Explicit y-flip in calibration transform |

**Deprecated/outdated:** none in the chosen path; `extended=True` variants of `get_drawings` exist but the plain form suffices (probe).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | AutoCAD MCP `plot_pdf` (or the DWG-to-PDF driver) emits a **vector** PDF with extractable paths/text for the D-16 work-copy exercise | Architecture / D-16 fixtures | The paired exercise would need a different producer (e.g. AutoCAD-confirmed export settings); fixture work shifts, core design unchanged |
| A2 | The sample DWG sections contain identifiable calibration anchors (a horizontal dimension pair and an elevation pair) on their plotted pages | Open Questions 1 | D-16 says to establish anchors during research/planning; if a section lacks usable pairs, pick another confirmed section — do not invent values |
| A3 | Exact ledger placement for the two new approval gates (gate-tagged rows vs new ledger file) and exact op names | Pattern 3 / Structure | Low: both are Claude's-discretion naming/shape choices; audit extension is required either way |
| A4 | `pymupdf.open` image-doc 96-dpi page-space conversion is stable across 1.28.x | Pitfall 1 | Verified empirically on 1.28.2 only; the calibration evidence records the factor so a future change is visible, not silently absorbed |
| A5 | The D-16 paired reference geometry can be reused from an existing Phase 3-confirmed run's summaries | Validation Architecture | If no suitable confirmed run exists in `runs/`, the exercise needs a fresh confirm pass on the work copy first |

## Open Questions (RESOLVED)

1. **RESOLVED: Which sample sections and anchors for the D-16 exercise?**
   - What we know: `templates/` contains **no cross-section PDF or image** (only a payment-summary PDF) — the paired sources must be *generated* from a work copy of `BVHC dao dap dot 13.dwg` `[VERIFIED: templates tree listing this session]`. D-16 explicitly defers section/anchor selection.
   - Plan-locked answer: D-16 is end-of-phase human UAT in 07-04, not a unit fixture. AutoCAD MCP opens a work copy, plots or exports one or two confirmed pages to a new PDF under the run, pymupdf writes a PNG raster twin as a new file, and the user marks the real anchors on that plot. Do not invent fixture measurements or sample-DWG numbers (D-16).
2. **RESOLVED: Accepted-audit treatment for PDF/image-only runs** (Pitfall 11).
   - Plan-locked answer: keep the golden gate untouched. PDF/image-only runs remain `audit-DRAFT.json`. `verify_golden` still requires `tabular.json` and both K95/K98 fixtures (07-04 `test_pdf_only_run_stays_draft`).
3. **RESOLVED: Calibration anchor projection detail:** Euclidean pair distance vs projection onto the confirmed tim axis.
   - Plan-locked answer: Euclidean pair distance via the existing `geometry._distance` Decimal helper; anchors must sit inside the region (07-02 `derive_calibration`).
4. **RESOLVED: Mixed-source ranges** (a PDF station between DWG stations in one AEA range).
   - Plan-locked answer: mixed-source AEA is allowed under the D-04 primary-source rule (one primary geometry per canonical station). The 07-02 parity tracer uses single-source ranges.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | everything | ✓ | 3.12.10 (probe) | — |
| pymupdf | page/thumbnail/paths/overlay | ✓ (dev group — move to runtime) | 1.28.2 (probe + uv.lock) | none (stack-locked) |
| shapely | existing area engine | ✓ | 2.1.2 (probe) | — |
| ezdxf | existing DWG path (untouched) | ✓ | 1.4.4 (probe) | — |
| pytest | Wave 0 / validation | ✓ | 9.1.1 (probe) | — |
| uv | venv/lock/run | ✓ | project standard | — |
| AutoCAD MCP host | D-16 work-copy PDF/PNG production only | ✓ per project records | `D:\projects\autocad-mcp` v3.0.0 `[CITED: .claude/CLAUDE.md]` | none for the paired exercise (unit tests are AutoCAD-free) |
| Pillow | not needed | not required | — | PyMuPDF writes PNG (`tobytes`) — probe-verified |

**Missing dependencies with no fallback:** none for the core implementation; the D-16 paired exercise needs AutoCAD (available per project records, not re-probed this session).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1 (`[VERIFIED: probe]`), configured in `pyproject.toml` (`pythonpath=["src"]`, `--import-mode=importlib`) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/test_pdf_ingest.py tests/test_pdf_calibration.py tests/test_pdf_geometry.py tests/test_pdf_volume.py -q` |
| Full suite command | `uv run pytest -q` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ING-05 | PDF/image sources register with hashes; images accepted after allowlist extension | unit | `uv run pytest tests/test_pdf_ingest.py -x -q` | ❌ Wave 0 |
| ING-05 | Page list + thumbnails; region proposal stored; station label proposal via words (user confirms) | unit | `uv run pytest tests/test_pdf_ingest.py -x -q` | ❌ Wave 0 |
| ING-05 | Calibration: anchors+scales derive in Decimal; H/V independent; fail-closed on bad anchors; section-local | unit | `uv run pytest tests/test_pdf_calibration.py -x -q` | ❌ Wave 0 |
| ING-05 | Two-step approval: geometry token stale after line edit, calibration kept; calibration change invalidates both | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ❌ Wave 0 |
| ING-05 | Vector picks + fragments-as-one-line; raster drafts registered as untrusted, never computed unconfirmed | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ❌ Wave 0 |
| ING-05 (crit. 2) | Unconfirmed/low-confidence section stays uncomputed (paused, no totals) | unit | `uv run pytest tests/test_pdf_geometry.py -x -q` | ❌ Wave 0 |
| ING-05 (crit. 3) | Confirmed section areas -> compute_section_areas kinds -> bridge -> compute_aea intervals/totals | unit | `uv run pytest tests/test_pdf_volume.py -x -q` | ❌ Wave 0 |
| ING-05 | Same numbers via core/CLI/MCP (envelope parity pattern) | unit (async) | `uv run pytest tests/test_kcs_mcp.py -q` (extend) | ✅ pattern exists |
| D-16 | Paired vector-PDF/raster exercise vs confirmed reference geometry | manual/UAT (requires_acad) | human checkpoint | ❌ planned UAT item |

**Fixture strategy:** unit fixtures are synthesized in-test with PyMuPDF (known page coordinates → known areas after calibration) — deterministic, no AutoCAD, no binary slop. The D-16 DWG-derived exercise is the phase's human-verified UAT item, not a unit fixture.

### Sampling Rate
- **Per task commit:** quick run command above
- **Per wave merge:** `uv run pytest -q`
- **Phase gate:** full suite green before `/gsd-verify-work`; the D-16 paired exercise is a named UAT checklist item with honest coverage limits (not proof for arbitrary scans)

### Wave 0 Gaps
- [ ] `tests/test_pdf_ingest.py` — source registration (images), pages/regions/station proposals
- [ ] `tests/test_pdf_calibration.py` — anchors → scales → transform, Decimal, fail-closed
- [ ] `tests/test_pdf_geometry.py` — picks/fragments/edits, tokens, unconfirmed-stays-uncomputed
- [ ] `tests/test_pdf_volume.py` — confirmed-area → TabularTable → compute_aea parity
- [ ] pyproject dependency move (pymupdf dev → runtime) verified by a test importing pymupdf

## Security Domain

### Applicable ASVS Categories (security_enforcement: true, ASVS L1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Single-user local tool; approval tokens are the compute authorization |
| V3 Session Management | no | No sessions; run_id directories only |
| V4 Access Control | partial | Content-hash approval tokens gate compute/official writes (existing `token_valid`, `assert_official_writable`) |
| V5 Input Validation | yes | Explicit fail-closed validation of calibration marks, anchor values, raster point sequences (Decimal-convertible, in-region, distinct, positive scales); `parse_station` for labels; error aggregation into one envelope |
| V6 Cryptography | yes | sha256 via stdlib `hashlib` only (existing `sha256_file`); never hand-rolled |
| V7 Errors/Logging | partial | Error envelopes (`status/data/artifacts/checkpoints/errors`) with aggregated error lists; no tracebacks past op boundaries |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Untrusted Antigravity raster point drafts entering quantities | Tampering / Elevation of privilege (of data) | Registered as drafts with proposer provenance; compute only behind the geometry approval token (D-10) |
| Wrong or guessed scale/datum becoming paid m³ | Tampering | Dual independent H/V confirmation, two-step approval, calibration hash in audit (CP-02, D-05..D-07, D-14) |
| Source overwrite / modification | Tampering | Read-only source policy, `verify_sources` hash lock, artifacts only under the run dir (ING-01) |
| Path traversal via user-supplied paths | Information disclosure / Tampering | Follow `require_working_dxf` precedent: resolved artifacts must live under the run directory `[VERIFIED: src/kcs_core/cad.py:176-191]` |
| File-type confusion (renamed binaries) | Tampering | PyMuPDF detects type from content; explicit suffix allowlist + parse errors fail closed |
| Silent repair/smoothing inventing geometry | Repudiation | No auto-repair; named exceptions; repair proposals only (inherited Phase 3 contracts) |

## Sources

### Primary (HIGH confidence — tool-verified this session)
- Local runtime probe: `uv run python` — PyMuPDF 1.28.2 on Python 3.12.10: `get_drawings()` item tuples, `get_text('words')` tuple shape, `get_pixmap(matrix=...)`, raster-doc behavior (0 drawings/0 words; page.rect = px×72/96), draw-on-copy round-trip, PNG bytes without Pillow
- `src/kcs_core/run.py:16` — source suffix allowlist; `src/kcs_core/geometry.py` — discovery/repairs/Decimal distance; `src/kcs_core/profile.py` — summary_hash/token_valid/official_provenance/legacy reviewer; `src/kcs_core/area.py` — kinds, units gate, token gate, excluded filter; `src/kcs_core/calc.py` — compute_aea contract; `src/kcs_core/tabular.py` — TableRow/TabularTable; `src/kcs_core/reconcile.py:248-272` — adapter precedent; `src/kcs_core/ops.py` — envelope + op surface + reviewer refusal; `src/kcs_core/audit.py` — LEDGERS/projection/golden acceptance; `src/kcs_core/golden_gate.py` — fail-closed gate; `src/kcs_core/cad.py` — DXF IR + require_working_dxf; `src/kcs_core/result.py` — writers/ledgers
- `tests/conftest.py:15-64` — canonical confirmed-summary shape; `tests/` inventory; `uv.lock` (pymupdf 1.28.2 dev-only); `pyproject.toml`
- Templates tree listing — no cross-section PDF/image source exists

### Secondary (MEDIUM confidence)
- [PyMuPDF Rect chapter](https://pymupdf.readthedocs.io/en/latest/rect.html) — y-axis top-to-bottom, units points 72/inch
- [PyMuPDF drawing/graphics recipes](https://pymupdf.readthedocs.io/en/latest/recipes-drawing-and-graphics.html) — `get_drawings()` path dict keys, item codes, Shape draw API, reconstruction-not-perfect caveat
- [PyMuPDF Document chapter](https://pymupdf.readthedocs.io/en/latest/document.html) — `pymupdf.open` filename/stream; images open as documents (convert_to_pdf recipe)
- [PyMuPDF Tutorial](https://pymupdf.readthedocs.io/en/latest/tutorial.html) — image file types openable as documents
- [PyMuPDF Page chapter](https://pymupdf.readthedocs.io/en/latest/page.html) — coordinates relative to unrotated page since v1.17; `cluster_drawings`

### Tertiary (LOW confidence — corroboration only)
- WebSearch synthesis on CAD-plot PDF extraction pitfalls (page-points-not-metres, text association unreliability, hidden-path return) — consistent with probe + project evidence; not used as sole authority

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — pymupdf version pinned in uv.lock, installed and probed; no new packages
- Architecture: HIGH — every contract read in source this session; adapter precedent exists and is exercised by reconcile tests
- Pitfalls: HIGH for probe/codebase-verified items; MEDIUM for doc-cited reconstruction caveats; websearch-only corroboration flagged LOW

**Research date:** 2026-09-05
**Valid until:** 2026-10-05 (stable stack; re-verify PyMuPDF only if the pin moves)

---

*Research for Phase 7 — Confirmed PDF/Image Ingest*