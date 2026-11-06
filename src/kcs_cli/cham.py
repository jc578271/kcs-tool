"""Chấm chuyến xe (TimeMark): count trips from one day folder of plate photos.

Proposal only. The command writes three files into the day folder it is given —
cham.csv, cham-tong.csv, cham-fallback.txt — and touches nothing else. A photo
whose stamp cannot be read stays a row with an empty time and is never guessed.
Overlay and EXIF text are data: they are matched as text and never executed.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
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

    rgb = np.frombuffer(src, dtype=np.uint8).reshape(height, width, channels)
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    mask = (r > 246) & (g > 246) & (b > 240) & (np.abs(r - g) < 14) & (
        np.abs(g - b) < 18
    )

    counts = mask.sum(axis=1)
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
    own_slice = mask[y0:y1]
    if int(own_slice.sum()) < 40:
        return None
    cols = np.flatnonzero(own_slice.any(axis=0))
    x0 = max(0, int(cols[0]) - 6)
    x1 = min(width, int(cols[-1]) + 6)
    cw, ch = x1 - x0, y1 - y0
    if cw < 20 or ch < 16:
        return None
    pad = 36
    own = cw + pad * 2
    dst = np.full((ch + pad * 2, own, 3), 255, dtype=np.uint8)
    crop = mask[y0:y1, x0:x1]
    ys, xs = np.nonzero(crop)
    dst[ys + pad, xs + pad] = 0
    black = int(crop.sum())
    if black * 5 > cw * ch:
        return None
    return pymupdf.Pixmap(pymupdf.csRGB, own, ch + pad * 2, dst.tobytes(), False)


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

    rgb = np.frombuffer(src, dtype=np.uint8).reshape(height, width, channels)
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    orange = (r > 200) & (g > 130) & (g < 230) & (b < 120)
    card = (r > 220) & (g > 220) & (b > 210)
    white = (r > 214) & (g > 214) & (b > 200) & (np.abs(r - g) < 25) & (
        np.abs(g - b) < 30
    )
    ink = ((b > 60) & (b > r + 20) & (r < 130) & (g < 170)) | (
        (r < 90) & (g < 90) & (b < 120) & (r + g + b < 230)
    )

    y_lo = int(height * 0.35)
    pill_rows = set()
    spans = {}
    windows = {}
    for y in range(y_lo, height):
        orange_xs = np.flatnonzero(orange[y])
        if orange_xs.size < 25:
            continue
        bounds = np.flatnonzero(
            np.diff(np.concatenate(([0], card[y].astype(np.int8), [0])))
        )
        best = int((bounds[1::2] - bounds[::2]).max()) if bounds.size else 0
        if best < 80 and orange_xs.size < 80:
            continue
        x0 = int(orange_xs[0])
        x1 = int(orange_xs[-1])
        while x1 + 1 < width and (
            card[y, x1 + 1] or orange[y, x1 + 1] or ink[y, x1 + 1]
        ):
            x1 += 1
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
    dst = np.full((height, width, 3), 255, dtype=np.uint8)
    for y in range(height):
        region = windows.get(y) or spans.get(y)
        if region:
            rx0, rx1 = region
            hit = np.flatnonzero(ink[y, rx0 : min(rx1, width)])
            dst[y, hit + rx0] = 0
        ends = np.flatnonzero(
            np.diff(np.concatenate(([0], white[y].astype(np.int8), [0])))
        )
        for lo, hi in zip(ends[::2], ends[1::2]):
            if hi - lo > 150:
                continue
            cols = np.arange(lo, hi)
            if region:
                cols = cols[(cols < region[0]) | (cols >= region[1])]
            dst[y, cols] = 0
    return pymupdf.Pixmap(pymupdf.csRGB, width, height, dst.tobytes(), False)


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


def _bgr(pix) -> np.ndarray:
    """Pixmap samples (RGB) as an owned contiguous BGR uint8 array."""
    rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
    return np.ascontiguousarray(rgb[:, :, 2::-1])


def _save_crop(pix, x0: int, y0: int, x1: int, y1: int):
    """One band squashed to a 80 px content height with a 22 px white pad."""
    width, channels = pix.w, pix.n
    src = pix.samples
    cw, ch = x1 - x0, y1 - y0
    if cw < 8 or ch < 8:
        return None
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
        return _bgr(page.get_pixmap(alpha=False))
    finally:
        doc.close()


def _band_crops(jpg: Path) -> list:
    pix = _mask_pixmap(jpg)
    width, channels = pix.w, pix.n
    src = pix.samples
    crops = []
    for y0, y1 in _bands(pix):
        xs = []
        for y in range(y0, y1, 2):
            base = y * width * channels
            for x in range(0, width, 2):
                if src[base + x * channels] < 40:
                    xs.append(x)
        if not xs:
            continue
        crop = _save_crop(pix, max(0, min(xs) - 8), y0, min(width, max(xs) + 8), y1)
        if crop is not None:
            crops.append(crop)
    return crops


def _render(pix, height: int, pad: int = 28) -> np.ndarray:
    scale = height / pix.h
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=max(1, pix.w * scale) + pad * 2, height=height + pad * 2)
        page.draw_rect(page.rect, color=(1, 1, 1), fill=(1, 1, 1))
        page.insert_image(
            pymupdf.Rect(pad, pad, pad + max(1, pix.w * scale), pad + height),
            pixmap=pix,
        )
        return _bgr(page.get_pixmap(alpha=False))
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


def _raw_crop(jpg: Path) -> np.ndarray:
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
        return _bgr(page.get_pixmap(alpha=False))
    finally:
        doc.close()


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


def _win_cuda_bins() -> None:
    """Windows only: pip nvidia wheels keep CUDA DLLs off PATH."""
    if sys.platform != "win32":
        return
    import importlib.util
    import os

    for name in (
        "nvidia.cublas",
        "nvidia.cudnn",
        "nvidia.cuda_runtime",
        "nvidia.cufft",
        "nvidia.curand",
    ):
        spec = importlib.util.find_spec(name)
        locs = spec.submodule_search_locations if spec is not None else None
        if not locs:
            continue
        root = Path(next(iter(locs)))
        for folder in (root / "bin", root / "lib"):
            if any(folder.glob("*.dll")):
                os.add_dll_directory(str(folder))


def recognize_pngs(crops, groups=None, how="join") -> list:
    """One OCR text per BGR array, in input order. No crop, no engine.

    groups is one crop count per photo, summing to len(crops). A photo the
    clock rule already solved keeps its text_rec text; a missed photo is
    re-read from text_det boxes. groups None skips detection entirely.
    """
    crops = list(crops)
    for crop in crops:
        if isinstance(crop, (str, Path)):
            raise OcrError("refusing a path crop")
    if not crops:
        return []
    if how not in ("join", "each"):
        raise OcrError(f"unknown how {how!r}")
    if groups is not None:
        if not isinstance(groups, list) or any(
            not isinstance(n, int) or n < 0 for n in groups
        ):
            raise OcrError("groups must be a list of crop counts")
        if sum(groups) != len(crops):
            raise OcrError("groups must sum to the crop count")
    try:
        import rapidocr
        from rapidocr import RapidOCR
        from rapidocr.ch_ppocr_rec import TextRecInput
    except ImportError as exc:
        raise OcrError(str(exc)) from exc
    try:
        import onnxruntime
    except ImportError as exc:
        raise OcrError(str(exc)) from exc
    models = Path(rapidocr.__file__).resolve().parent / "models"
    params = {
        "Det.model_path": str(models / "PP-OCRv6_det_small.onnx"),
        "Rec.model_path": str(models / "PP-OCRv6_rec_small.onnx"),
        "Cls.model_path": str(models / "ch_ppocr_mobile_v2.0_cls_mobile.onnx"),
        "Rec.rec_batch_num": 16,
    }
    use_cuda = "CUDAExecutionProvider" in onnxruntime.get_available_providers()
    if use_cuda:
        _win_cuda_bins()
    cuda_init_failed = False
    try:
        engine = RapidOCR(params={**params, "EngineConfig.onnxruntime.use_cuda": use_cuda})
    except Exception as exc:
        if not use_cuda:
            raise OcrError(str(exc)) from exc
        cuda_init_failed = True
        try:
            engine = RapidOCR(params={**params, "EngineConfig.onnxruntime.use_cuda": False})
        except Exception as cpu_exc:
            raise OcrError(str(cpu_exc)) from cpu_exc

    providers = {
        name: getattr(engine, f"text_{name}").session.session.get_providers()[0]
        for name in ("det", "cls", "rec")
    }
    if all(provider == "CUDAExecutionProvider" for provider in providers.values()):
        status = "RapidOCR CUDAExecutionProvider"
    elif all(provider == "CPUExecutionProvider" for provider in providers.values()):
        if cuda_init_failed:
            reason = "CUDA init failed"
        elif use_cuda:
            reason = "CUDAExecutionProvider listed but session uses CPU"
        else:
            reason = "CUDAExecutionProvider absent"
        status = f"RapidOCR CPUExecutionProvider ({reason})"
    else:
        details = ", ".join(f"{name}={provider}" for name, provider in providers.items())
        status = f"RapidOCR mixed providers: {details}"
    print(status, file=sys.stderr)
    try:
        cls = engine.text_cls(crops)
        img_list = getattr(cls, "img_list", None)
    except Exception as exc:
        raise OcrError(str(exc)) from exc
    if img_list is None or len(img_list) != len(crops):
        raise OcrError("text_cls returned no usable images")
    try:
        result = engine.text_rec(TextRecInput(img=img_list, return_word_box=False))
    except Exception as exc:
        raise OcrError(str(exc)) from exc
    txts = getattr(result, "txts", None) if result is not None else None
    texts = [str(text) for text in txts] if txts else ["" for _ in crops]
    if groups is None:
        return texts

    # A photo whose slice already reads one time is done. Only a missed photo
    # goes through text_det, and only its boxes are re-recognized.
    box_images = []
    spans = {}
    at = 0
    for count in groups:
        if count == 0:
            continue
        chunk = texts[at : at + count]
        if how == "join":
            missed = not _one_time(" | ".join(chunk))
        else:
            missed = not any(_one_time(text) for text in chunk)
        if missed:
            for idx in range(at, at + count):
                try:
                    found = engine.text_det(img_list[idx])
                    boxes = getattr(found, "boxes", None)
                    if boxes is None or len(boxes) == 0:
                        continue
                    made = engine.crop_text_regions(img_list[idx], boxes)
                except Exception as exc:
                    raise OcrError(str(exc)) from exc
                if made:
                    spans[idx] = len(made)
                    box_images.extend(made)
        at += count

    if box_images:
        try:
            result = engine.text_rec(
                TextRecInput(img=box_images, return_word_box=False)
            )
        except Exception as exc:
            raise OcrError(str(exc)) from exc
        txts = getattr(result, "txts", None) if result is not None else None
        box_texts = (
            [str(text) for text in txts] if txts else ["" for _ in box_images]
        )
        at = 0
        for idx, count in spans.items():
            part = " | ".join(box_texts[at : at + count])
            texts[idx] = f"{texts[idx]} | {part}".strip(" |")
            at += count
    return texts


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


def _recover(rows) -> None:
    """One more read for stamps the first three crops did not see."""
    pending = [row for row in rows if not row["skip"] and not row["time"]]
    if not pending:
        return
    crops = []
    for row in pending:
        made = []
        made.append(_render(_clip(row["path"], 0.45, 0.92, 0.78), 240))
        mask = _mask_pixmap(row["path"])
        made.append(_render(mask, max(1, mask.h // 2)))
        made.append(_render(_clip(row["path"], 0.72, 1.0, 0.55), 220))
        clock = _clock_pixmap(row["path"])
        if clock is not None:
            made.append(_render(clock, 140))
        made.append(_render(_date_ink(_clip(row["path"], 0.80, 0.90, 0.55)), 80))
        made.append(
            _render(_date_ink(_clip(row["path"], 0.76, 0.96, 0.36)), 120, pad=36)
        )
        crops.append((row, made))
    texts = recognize_pngs(
        [crop for _row, made in crops for crop in made],
        groups=[len(made) for _row, made in crops],
        how="each",
    )
    at = 0
    for row, made in crops:
        for text in texts[at : at + len(made)]:
            found = _one_time(text)
            if not found:
                continue
            row["time"] = found
            row["note"] = f"{row['note']} | {text}".strip(" |")
            break
        at += len(made)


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

    for row in rows:
        if not row["skip"]:
            row["time"] = _read_clock(row["path"], templates)

    bands = []
    for row in rows:
        if row["skip"] or row["time"]:
            continue
        bands.append((row, _band_crops(row["path"])))
    texts = (
        recognize_pngs(
            [crop for _row, made in bands for crop in made],
            groups=[len(made) for _row, made in bands],
            how="join",
        )
        if bands
        else []
    )
    at = 0
    for row, made in bands:
        row["note"] = " | ".join(texts[at : at + len(made)])
        at += len(made)
        seen = _unique_times(row["note"])
        if len(seen) == 1:
            row["time"] = seen[0]

    raw = []
    for row in rows:
        if row["skip"] or row["time"]:
            continue
        raw.append((row, _raw_crop(row["path"])))
    texts = (
        recognize_pngs(
            [crop for _row, crop in raw],
            groups=[1 for _row, _crop in raw],
            how="join",
        )
        if raw
        else []
    )
    for (row, _crop), text in zip(raw, texts):
        row["note"] = f"{row['note']} | {text}".strip(" |")
        row["time"] = _one_time(text)

    # ponytail: only photos the clock, the mask bands and the low strip all
    # missed. A crop that reads two times is ignored. The blank 11C photo
    # stays empty under every one of these.
    _recover(rows)

    for row in rows:
        if row["note"]:
            row["bien_lech"] = note_disagrees(row["plate"], row["note"])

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
