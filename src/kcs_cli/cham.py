"""Chấm chuyến xe (TimeMark): count trips from one day folder of plate photos.

Proposal only. The command writes three files into the day folder it is given —
cham.csv, cham-tong.csv, cham-fallback.txt — and touches nothing else. A photo
whose stamp cannot be read stays a row with an empty time and is never guessed.
Overlay and EXIF text are data: they are matched as text and never executed.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pymupdf

TW, TH = 20, 32

# The 17 eye-checked 43A-94619 clocks. Used ONLY to label glyphs cut from those
# clocks when they exist in the day folder — never as a time lookup.
TEMPLATE_LABELS = {
    "1790698881809": "0613",
    "1790698881832": "0658",
    "1790698881855": "0744",
    "1790698881879": "0830",
    "1790698881900": "0910",
    "1790698881924": "1005",
    "1790698881947": "1337",
    "1790698881971": "1420",
    "1790698881993": "1509",
    "1790698882015": "1601",
    "1790698882079": "1719",
    "1790698882101": "1741",
    "1790698882122": "1741",
    "1790698882146": "1754",
    "1790698882169": "1806",
    "1790698882191": "1900",
    "1790698882212": "1955",
}

_PLATE_CLEAN = re.compile(r"\d{2}[A-Z]\d{5}")
_PLATE_TOKEN = re.compile(r"\d{2}\s*[A-Za-z][\s-]*\d{5}(?!\d)")
_TIME = re.compile(r"(?<!\d)([01]\d|2[0-3])[:.]([0-5]\d)(?!\d)")

_OUTPUTS = ("cham.csv", "cham-tong.csv", "cham-fallback.txt")
_TONG_HEADER = "bien,anh,chuyen,anh_trung,khong_doc_duoc,gap_min_phut,gap_max_phut,gap_mean_phut"
_BATCH = 40


class OcrError(RuntimeError):
    """The Windows en-US OCR engine could not run."""


def normalize_plate(text: str | None) -> str | None:
    """43A94619 / 43A 94619 / 11 H-00243 -> 43A-94619 / 11H-00243; else None."""
    flat = re.sub(r"[\s-]+", "", text or "").upper()
    if not _PLATE_CLEAN.fullmatch(flat):
        return None
    return f"{flat[:3]}-{flat[3:]}"


def note_disagrees(folder_plate: str, ocr_text: str) -> bool:
    """True only when the note prints a DIFFERENT plate of the same shape."""
    if not ocr_text:
        return False
    for token in _PLATE_TOKEN.findall(ocr_text):
        other = normalize_plate(token)
        if other is not None and other != folder_plate:
            return True
    return False


def _minutes(text: str) -> int:
    hour, minute = text.split(":")
    return int(hour) * 60 + int(minute)


def summarize(pairs) -> dict:
    """Per plate: photo count, distinct non-empty times, duplicated photos,
    unreadable count and the integer-minute gaps between the distinct times."""
    by = defaultdict(list)
    for plate, time in pairs:
        by[plate].append(time)
    rows = {}
    tenth = Decimal("0.1")
    for plate in sorted(by):
        times = [t for t in by[plate] if t]
        counts = defaultdict(int)
        for time in times:
            counts[time] += 1
        uniq = sorted(counts)
        mins = [_minutes(t) for t in uniq]
        gaps = [b - a for a, b in zip(mins, mins[1:])]
        if gaps:
            gap_min, gap_max = min(gaps), max(gaps)
            mean = (Decimal(sum(gaps)) / Decimal(len(gaps))).quantize(
                tenth, rounding=ROUND_HALF_UP
            )
            gap_mean = str(mean)
        else:
            gap_min = gap_max = gap_mean = ""
        rows[plate] = {
            "anh": len(by[plate]),
            "chuyen": len(uniq),
            "anh_trung": sum(n for n in counts.values() if n > 1),
            "khong_doc_duoc": len(by[plate]) - len(times),
            "gap_min_phut": gap_min,
            "gap_max_phut": gap_max,
            "gap_mean_phut": gap_mean,
        }
    return rows


# --- the clock pixmap -------------------------------------------------------


def _core(r: int, g: int, b: int) -> bool:
    return r > 246 and g > 246 and b > 240 and abs(r - g) < 14 and abs(g - b) < 18


def _clock_pixmap(jpg: Path):
    """The bright stamp clock painted black-on-white and padded 36 px, or None."""
    doc = pymupdf.open(jpg)
    try:
        page = doc[0]
        rect = page.rect
        clip = pymupdf.Rect(
            rect.x0,
            rect.y0 + 0.42 * rect.height,
            rect.x0 + 0.55 * rect.width,
            rect.y0 + 0.86 * rect.height,
        )
        pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), clip=clip, alpha=False)
        width, height, channels = pix.w, pix.h, pix.n
        src = bytes(pix.samples)
    finally:
        doc.close()

    counts = []
    for y in range(height):
        base = y * width * channels
        hit = 0
        for x in range(width):
            i = base + x * channels
            if _core(src[i], src[i + 1], src[i + 2]):
                hit += 1
        counts.append(hit)
    best = (0, 0, 0)
    y = 0
    while y < height:
        if counts[y] < 12:
            y += 1
            continue
        start = y
        while y < height and counts[y] >= 8:
            y += 1
        if y - start > best[0]:
            best = (y - start, start, y)
    span, y0, y1 = best
    if span < 18:
        return None
    y0 = max(0, y0 - 4)
    y1 = min(height, y1 + 4)
    xs = []
    for yy in range(y0, y1):
        base = yy * width * channels
        for x in range(width):
            i = base + x * channels
            if _core(src[i], src[i + 1], src[i + 2]):
                xs.append(x)
    if len(xs) < 40:
        return None
    x0 = max(0, min(xs) - 6)
    x1 = min(width, max(xs) + 6)
    cw, ch = x1 - x0, y1 - y0
    if cw < 20 or ch < 16:
        return None
    pad = 36
    own = cw + pad * 2
    dst = bytearray([255]) * (own * (ch + pad * 2) * 3)
    black = 0
    for yy in range(ch):
        base = (y0 + yy) * width * channels
        for x in range(cw):
            i = base + (x0 + x) * channels
            if _core(src[i], src[i + 1], src[i + 2]):
                j = ((yy + pad) * own + (x + pad)) * 3
                dst[j] = dst[j + 1] = dst[j + 2] = 0
                black += 1
    if black * 5 > cw * ch:
        return None
    return pymupdf.Pixmap(pymupdf.csRGB, own, ch + pad * 2, bytes(dst), False)


def _glyphs(pix):
    """Four 20x32 glyphs cut the way digits_of cuts them, or None."""
    width, height, channels = pix.w, pix.h, pix.n
    src = pix.samples

    def ink(x: int, y: int) -> bool:
        return src[(y * width + x) * channels] < 128

    rows = [sum(1 for x in range(width) if ink(x, y)) for y in range(height)]
    best = (0, 0, 0)
    y = 0
    while y < height:
        if rows[y] < 8:
            y += 1
            continue
        start = y
        while y < height and rows[y] >= 4:
            y += 1
        if y - start > best[0]:
            best = (y - start, start, y)
    span, y0, y1 = best
    if span < 30:
        return None
    cols = [sum(1 for yy in range(y0, y1) if ink(x, yy)) for x in range(width)]
    runs = []
    x = 0
    while x < width:
        if cols[x] < 2:
            x += 1
            continue
        start = x
        while x < width and cols[x] >= 2:
            x += 1
        if x - start >= 10:
            runs.append((start, x))
    glyphs = []
    for a, b in runs:
        ys = [yy for yy in range(y0, y1) for xx in range(a, b) if ink(xx, yy)]
        if not ys:
            continue
        top, bottom = min(ys), max(ys) + 1
        if bottom - top < span * 0.55:
            continue
        bits = [1 if ink(xx, yy) else 0 for yy in range(top, bottom) for xx in range(a, b)]
        glyphs.append(_norm(bits, b - a, bottom - top))
        if len(glyphs) == 4:
            break
    if len(glyphs) != 4:
        return None
    return glyphs


def _norm(bits, bw: int, bh: int):
    out = []
    for y in range(TH):
        sy = min(bh - 1, y * bh // TH)
        for x in range(TW):
            out.append(bits[sy * bw + min(bw - 1, x * bw // TW)])
    return tuple(out)


def _hamming(a, b) -> int:
    return sum(x != y for x, y in zip(a, b))


def _classify(glyph, templates):
    best_d, best_g = 10**9, "?"
    for digit, samples in templates.items():
        if not samples:
            continue
        dist = min(_hamming(glyph, s) for s in samples)
        if dist < best_d:
            best_d, best_g = dist, digit
    return best_g, best_d


def _read_clock(jpg: Path, templates) -> str:
    """A strong four-digit read of the stamp clock, or ''."""
    pix = _clock_pixmap(jpg)
    if pix is None:
        return ""
    glyphs = _glyphs(pix)
    if glyphs is None:
        return ""
    text, dists = "", []
    for glyph in glyphs:
        digit, dist = _classify(glyph, templates)
        text += digit
        dists.append(dist)
    if max(dists) > 80:
        return ""
    if int(text[:2]) > 23 or int(text[2:]) > 59:
        return ""
    return f"{text[:2]}:{text[2:]}"


# --- the stamp mask and its OCR crops ---------------------------------------


def _orange(r: int, g: int, b: int) -> bool:
    return r > 200 and 130 < g < 230 and b < 120


def _card(r: int, g: int, b: int) -> bool:
    return r > 220 and g > 220 and b > 210


def _white(r: int, g: int, b: int) -> bool:
    # core of the stamp only; a looser cut paints a second outline
    return r > 214 and g > 214 and b > 200 and abs(r - g) < 25 and abs(g - b) < 30


def _ink(r: int, g: int, b: int) -> bool:
    blue = b > 60 and b > r + 20 and r < 130 and g < 170
    black = r < 90 and g < 90 and b < 120 and (r + g + b) < 230
    return blue or black


def _mask_pixmap(jpg: Path):
    """The stamp mask (40% down, 78% wide, scale 3) as a white-background pixmap."""
    doc = pymupdf.open(jpg)
    try:
        page = doc[0]
        rect = page.rect
        clip = pymupdf.Rect(
            rect.x0, rect.y0 + 0.40 * rect.height, rect.x0 + 0.78 * rect.width, rect.y1
        )
        pix = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=clip, alpha=False)
        width, height, channels = pix.w, pix.h, pix.n
        src = bytes(pix.samples)
    finally:
        doc.close()

    dst = bytearray([255]) * (width * height * 3)
    y_lo = int(height * 0.35)
    pill_rows = set()
    spans = {}
    windows = {}
    for y in range(y_lo, height):
        base = y * width * channels
        orange_xs = []
        run = 0
        best = 0
        for x in range(width):
            i = base + x * channels
            r, g, b = src[i], src[i + 1], src[i + 2]
            if _orange(r, g, b):
                orange_xs.append(x)
            if _card(r, g, b):
                run += 1
                best = max(best, run)
            else:
                run = 0
        if len(orange_xs) < 25:
            continue
        if best < 80 and len(orange_xs) < 80:
            continue
        x0 = orange_xs[0]
        x1 = orange_xs[-1]
        x = x1
        while x + 1 < width:
            i = base + (x + 1) * channels
            r, g, b = src[i], src[i + 1], src[i + 2]
            if _card(r, g, b) or _orange(r, g, b) or _ink(r, g, b):
                x += 1
                x1 = x
            else:
                break
        spans[y] = (x0, x1 + 1)
        windows[y] = (x0, min(width, x0 + 860))
        pill_rows.add(y)
    # digit rows sit inside the pill but orange may be only on the badge band
    if pill_rows:
        ys = sorted(pill_rows)
        bands = []
        a = b = ys[0]
        for y in ys[1:]:
            if y <= b + 18:
                b = y
            else:
                bands.append((a, b))
                a = b = y
        bands.append((a, b))
        for a, b in bands:
            span_x = [spans[y] for y in range(a, b + 1) if y in spans]
            x0 = min(s[0] for s in span_x)
            x1 = max(s[1] for s in span_x)
            win = [windows[y] for y in range(a, b + 1) if y in windows]
            wx0 = min(s[0] for s in win) if win else x0
            wx1 = max(s[1] for s in win) if win else x0
            for y in range(max(y_lo, a - 6), min(height, b + 8)):
                spans[y] = (x0, x1)
                windows[y] = (wx0, wx1)
                pill_rows.add(y)
    for y in range(height):
        base = y * width * channels
        region = windows.get(y) or spans.get(y)
        if region:
            a, b = region
            for x in range(a, min(b, width)):
                i = base + x * channels
                if _ink(src[i], src[i + 1], src[i + 2]):
                    k = (y * width + x) * 3
                    dst[k] = dst[k + 1] = dst[k + 2] = 0
        x = 0
        while x < width:
            i = base + x * channels
            if not _white(src[i], src[i + 1], src[i + 2]):
                x += 1
                continue
            x2 = x + 1
            while x2 < width:
                j = base + x2 * channels
                if _white(src[j], src[j + 1], src[j + 2]):
                    x2 += 1
                else:
                    break
            if x2 - x <= 150:
                for xx in range(x, x2):
                    if region and region[0] <= xx < region[1]:
                        continue
                    k = (y * width + xx) * 3
                    dst[k] = dst[k + 1] = dst[k + 2] = 0
            x = x2
    return pymupdf.Pixmap(pymupdf.csRGB, width, height, bytes(dst), False)


def _bands(pix) -> list:
    """Dark row groups of the mask, at least 22 px tall."""
    width, height, channels = pix.w, pix.h, pix.n
    src = pix.samples
    rows = []
    for y in range(height):
        base = y * width * channels
        hit = 0
        for x in range(0, width, 3):
            if src[base + x * channels] < 40:
                hit += 1
        if hit > 8:
            rows.append(y)
    if not rows:
        return []
    groups = []
    a = b = rows[0]
    for y in rows[1:]:
        if y <= b + 10:
            b = y
        else:
            groups.append((a, b))
            a = b = y
    groups.append((a, b))
    return [(a, b) for a, b in groups if b - a > 22]


def _save_crop(pix, x0: int, y0: int, x1: int, y1: int, dest: Path) -> bool:
    """One band squashed to a 80 px content height with a 22 px white pad."""
    width, channels = pix.w, pix.n
    src = pix.samples
    cw, ch = x1 - x0, y1 - y0
    if cw < 8 or ch < 8:
        return False
    sub = bytearray(cw * ch * 3)
    for y in range(ch):
        base = (y0 + y) * width * channels
        for x in range(cw):
            i = base + (x0 + x) * channels
            j = (y * cw + x) * 3
            sub[j] = src[i]
            sub[j + 1] = src[i + 1]
            sub[j + 2] = src[i + 2]
    sp = pymupdf.Pixmap(pymupdf.csRGB, cw, ch, bytes(sub), False)
    content_h, pad = 80, 22
    scale = content_h / ch
    dw, dh = max(1, round(cw * scale)), content_h
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=dw + pad * 2, height=dh + pad * 2)
        page.draw_rect(page.rect, color=(1, 1, 1), fill=(1, 1, 1))
        page.insert_image(pymupdf.Rect(pad, pad, pad + dw, pad + dh), pixmap=sp)
        out = page.get_pixmap(alpha=False)
        out.save(str(dest))
    finally:
        doc.close()
    return True


def _band_crops(jpg: Path, work: Path, stem: str) -> list:
    pix = _mask_pixmap(jpg)
    width, channels = pix.w, pix.n
    src = pix.samples
    paths = []
    for i, (y0, y1) in enumerate(_bands(pix)):
        xs = []
        for y in range(y0, y1, 2):
            base = y * width * channels
            for x in range(0, width, 2):
                if src[base + x * channels] < 40:
                    xs.append(x)
        if not xs:
            continue
        dest = work / f"{stem}__{i}.png"
        if _save_crop(pix, max(0, min(xs) - 8), y0, min(width, max(xs) + 8), y1, dest):
            paths.append(dest)
    return paths


def _render(pix, dest: Path, height: int, pad: int = 28) -> None:
    scale = height / pix.h
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=max(1, pix.w * scale) + pad * 2, height=height + pad * 2)
        page.draw_rect(page.rect, color=(1, 1, 1), fill=(1, 1, 1))
        page.insert_image(
            pymupdf.Rect(pad, pad, pad + max(1, pix.w * scale), pad + height),
            pixmap=pix,
        )
        page.get_pixmap(alpha=False).save(str(dest))
    finally:
        doc.close()


def _clip(jpg: Path, y0: float, y1: float, x1: float, zoom: float = 2):
    doc = pymupdf.open(jpg)
    try:
        page = doc[0]
        rect = page.rect
        clip = pymupdf.Rect(
            rect.x0,
            rect.y0 + y0 * rect.height,
            rect.x0 + x1 * rect.width,
            rect.y0 + y1 * rect.height,
        )
        return page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)
    finally:
        doc.close()


def _raw_crop(jpg: Path, dest: Path) -> bool:
    """The lower-left 66%..94% strip scaled to 240 px tall."""
    doc = pymupdf.open(jpg)
    try:
        page = doc[0]
        rect = page.rect
        clip = pymupdf.Rect(
            rect.x0,
            rect.y0 + 0.66 * rect.height,
            rect.x0 + 0.70 * rect.width,
            rect.y0 + 0.94 * rect.height,
        )
        pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), clip=clip, alpha=False)
    finally:
        doc.close()
    height = 240
    scale = height / pix.h
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=max(1, pix.w * scale), height=height)
        page.insert_image(page.rect, pixmap=pix)
        out = page.get_pixmap(alpha=False)
        out.save(str(dest))
    finally:
        doc.close()
    return True


def _unique_times(text: str) -> list:
    """HH:MM values in text. A split `0 9: 08` is one time; two times stay two."""
    flat = re.sub(
        r"(?<!\d)(\d)\s+(\d)\s*:\s*(\d{2})(?!\d)",
        r"\1\2:\3",
        text or "",
    )
    flat = re.sub(
        r"(?<!\d\s)(?<!\d)(\d{1,2})\s*:\s*(\d{2})(?!\d)",
        lambda match: f"{int(match.group(1)):02d}:{match.group(2)}",
        flat,
    )
    return sorted({f"{h}:{m}" for h, m in _TIME.findall(flat)})


def _one_time(text: str) -> str:
    seen = _unique_times(text)
    return seen[0] if len(seen) == 1 else ""


# --- Windows OCR ------------------------------------------------------------

_OCR_PS = r"""
param([Parameter(Mandatory=$true)][string]$List, [Parameter(Mandatory=$true)][string]$Out)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($WinRtTask, $ResultType) {
  $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
  $netTask = $asTask.Invoke($null, @($WinRtTask))
  $netTask.Wait(-1) | Out-Null
  $netTask.Result
}
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language -ArgumentList 'en-US'))
if ($null -eq $engine) { [Console]::Error.WriteLine('ocr_engine_missing en-US'); exit 1 }
$lines = New-Object System.Collections.Generic.List[string]
foreach ($p in [System.IO.File]::ReadAllLines($List, [System.Text.Encoding]::UTF8)) {
  if ([string]::IsNullOrWhiteSpace($p)) { continue }
  $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($p)) ([Windows.Storage.StorageFile])
  $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
  $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $ocr = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
  $stream.Dispose()
  $text = ($ocr.Lines | ForEach-Object { $_.Text }) -join ' | '
  $lines.Add($p + "`t" + $text)
}
[System.IO.File]::WriteAllLines($Out, $lines, (New-Object System.Text.UTF8Encoding $false))
"""


def recognize_pngs(paths) -> dict:
    """path -> OCR text, one powershell process per batch. No path, no process."""
    wanted = [Path(p) for p in paths]
    if not wanted:
        return {}
    work = Path(tempfile.mkdtemp(prefix="kcs-cham-"))
    try:
        script = work / "ocr.ps1"
        script.write_text(_OCR_PS, encoding="utf-8-sig")
        found = {}
        for start in range(0, len(wanted), _BATCH):
            batch = wanted[start : start + _BATCH]
            listing = work / f"paths{start}.txt"
            listing.write_text("\n".join(str(p) for p in batch), encoding="utf-8")
            out = work / f"out{start}.tsv"
            try:
                proc = subprocess.run(
                    [
                        "powershell.exe",
                        "-NoProfile",
                        "-File",
                        str(script),
                        "-List",
                        str(listing),
                        "-Out",
                        str(out),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=1800,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                raise OcrError(str(exc)) from exc
            if proc.returncode != 0:
                raise OcrError((proc.stderr or "").strip() or f"ocr rc {proc.returncode}")
            for line in out.read_text(encoding="utf-8").splitlines():
                name, _, text = line.partition("\t")
                if name:
                    found[Path(name)] = text
        return found
    finally:
        shutil.rmtree(work, ignore_errors=True)


# --- one day ----------------------------------------------------------------


def _day_photos(day: Path) -> list:
    photos = []
    for child in sorted(p for p in day.iterdir() if p.is_dir()):
        plate = normalize_plate(child.name) or child.name
        for jpg in sorted(p for p in child.iterdir() if p.suffix.lower() == ".jpg"):
            photos.append((plate, jpg))
    return photos


def _templates(photos) -> dict:
    """Glyph samples labelled from the template clocks that exist in this day."""
    wanted = set(TEMPLATE_LABELS)
    templates = {str(d): [] for d in range(10)}
    for _plate, jpg in photos:
        stem = jpg.name.split("_", 1)[0]
        if stem not in wanted:
            continue
        pix = _clock_pixmap(jpg)
        if pix is None:
            continue
        glyphs = _glyphs(pix)
        if glyphs is None:
            continue
        for glyph, digit in zip(glyphs, TEMPLATE_LABELS[stem]):
            templates[digit].append(glyph)
    return templates


def _date_ink(pix):
    """Near-white date-line glyphs. Dirt fails the channel-gap test."""
    width, height, channels = pix.w, pix.h, pix.n
    src = pix.samples
    dst = bytearray([255]) * (width * height * 3)
    for y in range(height):
        for x in range(width):
            i = (y * width + x) * channels
            r, g, b = src[i], src[i + 1], src[i + 2]
            if r > 185 and g > 185 and b > 175 and abs(r - g) < 28 and abs(g - b) < 32:
                j = (y * width + x) * 3
                dst[j] = dst[j + 1] = dst[j + 2] = 0
    return pymupdf.Pixmap(pymupdf.csRGB, width, height, bytes(dst), False)


def _recover(rows, work: Path) -> None:
    """One more read for stamps the first three crops did not see."""
    pending = [row for row in rows if not row["skip"] and not row["time"]]
    if not pending:
        return
    crops = []
    for row in pending:
        stem = row["name"].split("_", 1)[0]
        made = []
        wide = work / f"wide-{stem}.png"
        _render(_clip(row["path"], 0.45, 0.92, 0.78), wide, 240)
        made.append(wide)
        half = work / f"half-{stem}.png"
        mask = _mask_pixmap(row["path"])
        _render(mask, half, max(1, mask.h // 2))
        made.append(half)
        low = work / f"low-{stem}.png"
        _render(_clip(row["path"], 0.72, 1.0, 0.55), low, 220)
        made.append(low)
        clock = _clock_pixmap(row["path"])
        if clock is not None:
            clk = work / f"clk-{stem}.png"
            _render(clock, clk, 140)
            made.append(clk)
        date = work / f"date-{stem}.png"
        _render(_date_ink(_clip(row["path"], 0.80, 0.90, 0.55)), date, 80)
        made.append(date)
        big = work / f"big-{stem}.png"
        _render(_date_ink(_clip(row["path"], 0.76, 0.96, 0.36)), big, 120, pad=36)
        made.append(big)
        crops.append((row, made))
    texts = recognize_pngs([path for _row, made in crops for path in made])
    for row, made in crops:
        for path in made:
            found = _one_time(texts.get(path, ""))
            if not found:
                continue
            row["time"] = found
            extra = texts.get(path, "")
            row["note"] = f"{row['note']} | {extra}".strip(" |")
            break


def _row_sort(row) -> tuple:
    return (row["plate"], 1 if not row["time"] else 0, row["time"], row["name"])


def _lines(rows) -> tuple:
    """(cham.csv lines, sorted relative paths of every unreadable photo)."""
    body = ["bien_so,thoi_gian,anh,ghi_chu"]
    fallback = []
    for row in sorted(rows, key=_row_sort):
        notes = []
        if not row["time"]:
            notes.append("khong_doc_duoc")
            fallback.append(f"{row['plate']}/{row['name']}")
        if row["bien_lech"]:
            notes.append("bien_lech")
        body.append(
            f"{row['plate']},{row['time']},{row['plate']}/{row['name']},{';'.join(notes)}"
        )
    return body, sorted(fallback)


def _write(path: Path, lines) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("".join(f"{line}\n" for line in lines))


def run(day) -> int:
    day = Path(day)
    if not day.is_dir():
        print(f"khong phai thu muc: {day}", file=sys.stderr)
        return 1
    for name in _OUTPUTS:
        if (day / name).exists():
            print(f"da_co {day / name}")
            return 2

    rows = []
    photos = _day_photos(day)
    for plate, jpg in photos:
        skip = "\t" in jpg.name or "\n" in jpg.name
        rows.append(
            {
                "plate": plate,
                "name": jpg.name,
                "path": jpg,
                "time": "",
                "note": "",
                "bien_lech": False,
                "skip": skip,
            }
        )
    templates = _templates(photos)

    work = Path(tempfile.mkdtemp(prefix="kcs-cham-"))
    try:
        for row in rows:
            if not row["skip"]:
                row["time"] = _read_clock(row["path"], templates)

        crops = {}
        for row in rows:
            if row["skip"] or row["time"]:
                continue
            crops[row["name"]] = _band_crops(row["path"], work, row["name"].split("_", 1)[0])
        band_paths = [p for paths in crops.values() for p in paths]
        texts = recognize_pngs(band_paths) if band_paths else {}
        for row in rows:
            if row["skip"] or row["time"]:
                continue
            paths = crops.get(row["name"], [])
            row["note"] = " | ".join(texts.get(p, "") for p in paths)
            seen = _unique_times(row["note"])
            if len(seen) == 1:
                row["time"] = seen[0]

        raw = {}
        for row in rows:
            if row["skip"] or row["time"]:
                continue
            stem = row["name"].split("_", 1)[0]
            dest = work / f"raw-{stem}.png"
            if _raw_crop(row["path"], dest):
                raw[row["name"]] = dest
        texts = recognize_pngs(list(raw.values())) if raw else {}
        for row in rows:
            if row["skip"] or row["time"]:
                continue
            dest = raw.get(row["name"])
            text = texts.get(dest, "") if dest else ""
            row["note"] = f"{row['note']} | {text}".strip(" |")
            row["time"] = _one_time(text)

        # ponytail: only photos the clock, the mask bands and the low strip all
        # missed. A crop that reads two times is ignored. The blank 11C photo
        # stays empty under every one of these.
        _recover(rows, work)

        for row in rows:
            if row["note"]:
                row["bien_lech"] = note_disagrees(row["plate"], row["note"])
    finally:
        shutil.rmtree(work, ignore_errors=True)

    totals = summarize((r["plate"], r["time"]) for r in rows)
    body, fallback = _lines(rows)
    tong = [_TONG_HEADER]
    for plate in sorted(totals):
        stats = totals[plate]
        tong.append(
            ",".join(
                [
                    plate,
                    str(stats["anh"]),
                    str(stats["chuyen"]),
                    str(stats["anh_trung"]),
                    str(stats["khong_doc_duoc"]),
                    str(stats["gap_min_phut"]),
                    str(stats["gap_max_phut"]),
                    str(stats["gap_mean_phut"]),
                ]
            )
        )
    _write(day / "cham.csv", body)
    _write(day / "cham-tong.csv", tong)
    _write(day / "cham-fallback.txt", fallback)

    print(f"cham.csv {len(body) - 1} dong")
    print(f"cham-tong.csv {len(totals)} bien")
    print(f"tong_chuyen {sum(s['chuyen'] for s in totals.values())}")
    print(f"fallback {len(fallback)}")
    return 0
