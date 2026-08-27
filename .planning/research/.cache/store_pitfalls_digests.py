import json
import subprocess
from pathlib import Path

GSD = r"C:\Users\ngleh\.claude\gsd-core\bin\gsd-tools.cjs"

items = [
    {
        "key": "e6ea71f6251bc0c396fab1f3e324f62b3d68c691e3e670b69fda56f9e68e16b0",
        "content": "openpyxl does not edit VBA; keep_vba=True copies vbaProject.bin into wb.vba_archive and must save as .xlsm. Official drawings reader drops WMF with UserWarning because it cannot save that format, drops all images if Pillow is missing, and warns that DrawingML support is charts/images only so shapes are lost. Print_Area/Print_Titles are reserved defined names mapped to ws.print_area; whole-column or named print areas can be discarded on save. Observed on sample K95/K98 XLSM load: WMF images dropped. Do not treat openpyxl round-trip as lossless; reassert print areas and compare VBA/media/defined-name inventory after save, or fill via Excel COM on Windows.",
        "source": "web",
        "provider": "webfetch",
        "confidence": "MEDIUM",
        "kind": "docs",
    },
    {
        "key": "957e9aa33c8ca840e3c2b1d6156ba39898444e890d155f04a6e8db0691729d3f",
        "content": "Shapely does not validate on construction. Invalid self-intersecting polygons still expose .area; overlapping MultiPolygon members double-count until unary_union. make_valid can split a bow-tie into a MultiPolygon (areas add) or a GeometryCollection with leftover LineStrings (zero area); buffer(0) is an unreliable cleaner. Polygon.area is non-negative; signed area is orientation-only. Refuse area for is_valid=False, log is_valid_reason, and do not silent-repair into a quantity.",
        "source": "web",
        "provider": "webfetch",
        "confidence": "MEDIUM",
        "kind": "docs",
    },
    {
        "key": "d0e5b507f4a06706f3d89edc62869afac62557a53f97550bffb0c6f29be9e4d3",
        "content": "ezdxf reads DXF natively; DWG requires separately installed ODA File Converter via ezdxf.addons.odafc. Coordinates are unitless; $INSUNITS is modelspace units (6=meters, 4=mm); modelspace.units is always 0 and must not be used. No implicit unit conversion. LWPOLYLINE bulge is sagitta/(half chord); get_points('xy') drops arcs to chords. Closed flag controls last-to-first bulge. Iterate modelspace query, not doc.entities which mixes paperspace. Sample drawing is AC1021 DWG.",
        "source": "web",
        "provider": "webfetch",
        "confidence": "MEDIUM",
        "kind": "docs",
    },
    {
        "key": "9e3a7eade57e7ffb6f331aab8ee37e3460c4a01cd5c30e5f9cf44688fcda43d6",
        "content": "Average-end-area V=(A1+A2)/2*L is exact only when the solid is a prism/wedge; it mis-estimates when width and height change in opposite directions and when L spans a slope/template break. Practice requires extra sections at grade/ground breaks and actual station deltas, not assumed equal spacing. For a partial chainage bound inside an interval, insert an interpolated area at the bound and split L. Carry full precision; round only at the documented report stage. Sample KCS dtich/KL formulas implement AEA including first-row A/2*L and irregular L at 30763.93.",
        "source": "web",
        "provider": "websearch",
        "confidence": "MEDIUM",
        "kind": "web",
    },
    {
        "key": "61ca241b96afdae611f4fc6858670fd4d3c7bd4fc5b729bf471ebe5610d6a457",
        "content": "INSUNITS mismatch (mm vs m) scales lengths by 1000 and areas by 1e6. Autodesk documents auto-scale of blocks/xrefs/images when source and target INSUNITS differ. ezdxf: no implicit conversion; $LUNITS is display-only. Plot-log scales (sample 1:0.213993 vs 1:0.19538) are paperspace plot scales, not model units. Always measure a known dimension after ingest and require user confirmation of independent H and V scales before computing area.",
        "source": "web",
        "provider": "websearch",
        "confidence": "MEDIUM",
        "kind": "web",
    },
    {
        "key": "553fee45c4942513547373c447b5ad844797cd28fbd66c9f5d3ae9263709f258",
        "content": "Vector PDFs retain snapable geometry and extractable text; raster/scan PDFs require calibration and OCR. Wrong scale silently multiplies every length and squares into area. OCR on engineering sheets fails on overlapping labels, mixed scales, and rotated text. Sample plot.log shows CAD printed through PDF reDirect at inconsistent plot scales. Never compute from PDF/image until the user confirms scale, tim, elevations, and line roles; treat OCR as proposal not truth.",
        "source": "web",
        "provider": "websearch",
        "confidence": "MEDIUM",
        "kind": "web",
    },
    {
        "key": "8fe53cac583bef152d482d7ff82bdbe895eab4082a508e53d5f254aa18fb6ebc",
        "content": "Saving .xlsm without keep_vba or as .xlsx strips macros. openpyxl still drops WMF, incomplete DrawingML, and some print-area defined names. Microsoft guidance for macro workbooks: copy a complete .xlsm, change only designated cells, preserve PageSetup/PrintArea, recalculate in Excel, export PDF from Excel so print areas are honored. On this Windows+Office target, prefer shutil copy of the template plus Excel COM for recalc/PDF; use openpyxl only if a post-save inventory proves VBA, names, print areas, and images survived.",
        "source": "web",
        "provider": "websearch",
        "confidence": "MEDIUM",
        "kind": "web",
    },
    {
        "key": "ad606bdd15a5e3f97b3d7e288a377462f18248af5526ad7cfb2bb0bab6ab3cc2",
        "content": "Win32 MAX_PATH is 260 chars unless the process opts into long paths (LongPathsEnabled registry plus longPathAware manifest). \\\\?\\ prefix requires absolute backslash paths and disables slash/dot normalization. NTFS treats names as opaque WCHAR; do not NFC-normalize when opening files. Sample dossier paths mix Vietnamese, spaces, plus signs, and commas (Km30+763,93). Python 3 uses Unicode APIs but can still hit MAX_PATH; enable long paths or prefix, and keep source/display strings un-normalized while using a separate canonical key for matching.",
        "source": "web",
        "provider": "webfetch",
        "confidence": "MEDIUM",
        "kind": "web",
    },
]

for item in items:
    cmd = [
        "node",
        GSD,
        "query",
        "research-store",
        "put",
        item["key"],
        "--content",
        item["content"],
        "--source",
        item["source"],
        "--provider",
        item["provider"],
        "--confidence",
        item["confidence"],
        "--kind",
        item["kind"],
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(item["key"][:12], r.returncode, (r.stdout or r.stderr)[:300])
