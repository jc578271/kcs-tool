"""kcs cham pure rules — no photo fixture, no OCR engine, no host needed."""

import sys
import types
from pathlib import Path

from kcs_cli import cham
from kcs_cli import main as cli_main

# The 17 eye-checked 43A-94619 clock stems the template labels are cut from.
# 1790698882036 (16:50) and 1790698882058 (17:02) are deliberately NOT here.
EYE_STEMS = {
    "1790698881809",
    "1790698881832",
    "1790698881855",
    "1790698881879",
    "1790698881900",
    "1790698881924",
    "1790698881947",
    "1790698881971",
    "1790698881993",
    "1790698882015",
    "1790698882079",
    "1790698882101",
    "1790698882122",
    "1790698882146",
    "1790698882169",
    "1790698882191",
    "1790698882212",
}


def _spy(monkeypatch, calls):
    def fake(paths):
        calls.append(list(paths))
        return {}

    monkeypatch.setattr(cham, "recognize_pngs", fake)


def test_normalize_plate_inserts_one_hyphen_or_nothing():
    assert cham.normalize_plate("43A94619") == "43A-94619"
    assert cham.normalize_plate("43A 94619") == "43A-94619"
    assert cham.normalize_plate("11 H-00243") == "11H-00243"
    assert cham.normalize_plate("43A9461") is None
    assert cham.normalize_plate("43AA94619") is None


def test_note_disagrees_only_on_a_different_plate_of_the_same_shape():
    assert cham.note_disagrees("43A-94619", "") is False
    assert cham.note_disagrees("43A-94619", "Ghi chú: 43A 94619") is False
    assert cham.note_disagrees("11H-00243", "Ghi chú: 111100243") is False
    assert cham.note_disagrees("11H-00243", "Ghi chú: 111400243") is False
    assert cham.note_disagrees("43A-94619", "Ghi chú: 43B94619") is True
    assert cham.note_disagrees("11H-00243", "Ghi chú: 11C-00243") is True


def test_summarize_counts_a_duplicated_minute_as_one_trip():
    times = [
        "06:13", "06:58", "07:44", "08:30", "09:10", "10:05", "13:37", "14:20", "15:09",
        "16:01", "16:50", "17:02", "17:19", "17:41", "17:41", "17:54", "18:06", "19:00", "19:55",
    ]
    row = cham.summarize(("43A-94619", t) for t in times)["43A-94619"]
    assert row == {
        "anh": 19,
        "chuyen": 18,
        "anh_trung": 2,
        "khong_doc_duoc": 0,
        "gap_min_phut": 12,
        "gap_max_phut": 212,
        "gap_mean_phut": "48.4",
    }


def test_summarize_drops_empty_times_before_the_trip_count():
    pairs = [("11C-05025", f"{6 + i:02d}:00") for i in range(14)]
    pairs.append(("11C-05025", ""))
    row = cham.summarize(pairs)["11C-05025"]
    assert row["anh"] == 15
    assert row["chuyen"] == 14
    assert row["khong_doc_duoc"] == 1


def test_summarize_two_duplicated_minutes_are_four_photos():
    row = cham.summarize(
        [("b", "07:00"), ("b", "07:00"), ("b", "08:00"), ("b", "08:00")]
    )["b"]
    assert row["chuyen"] == 2
    assert row["anh_trung"] == 4
    assert row["anh"] == 4


def test_summarize_gap_mean_is_half_up_to_one_decimal():
    row = cham.summarize(
        ("b", t) for t in ["00:00", "00:01", "00:02", "00:03", "00:05"]
    )["b"]
    assert row["gap_min_phut"] == 1
    assert row["gap_max_phut"] == 2
    assert row["gap_mean_phut"] == "1.3"


def test_summarize_without_gaps_leaves_the_three_gap_fields_empty():
    row = cham.summarize([("b", "07:00"), ("b", "07:00")])["b"]
    assert row["gap_min_phut"] == ""
    assert row["gap_max_phut"] == ""
    assert row["gap_mean_phut"] == ""


def test_unique_times_joins_a_split_hour_and_keeps_two_clocks():
    assert cham._unique_times("89H14642 0 9: 08") == ["09:08"]
    assert cham._unique_times("08 : 27") == ["08:27"]
    assert cham._unique_times("06:13 07:44") == ["06:13", "07:44"]
    assert cham._one_time("1 9:08") == "19:08"
    assert cham._one_time("") == ""


def test_template_labels_are_the_seventeen_43a_eye_clocks():
    assert set(cham.TEMPLATE_LABELS) == EYE_STEMS
    assert "1790698882036" not in cham.TEMPLATE_LABELS
    assert "1790698882058" not in cham.TEMPLATE_LABELS


def test_build_parser_accepts_cham():
    args = cli_main.build_parser().parse_args(["cham", "some-day"])
    assert args.day == Path("some-day")
    assert args.func is cli_main._cmd_cham


def test_run_on_an_empty_day_writes_the_three_files_without_ocr(tmp_path, monkeypatch, capsys):
    calls = []
    _spy(monkeypatch, calls)

    assert cham.run(tmp_path) == 0

    assert "tong_chuyen 0" in capsys.readouterr().out
    assert calls == []
    assert (tmp_path / "cham.csv").read_text(encoding="utf-8-sig").splitlines() == [
        "bien_so,thoi_gian,anh,ghi_chu"
    ]
    assert (tmp_path / "cham-tong.csv").read_text(encoding="utf-8-sig").splitlines() == [
        "bien,anh,chuyen,anh_trung,khong_doc_duoc,gap_min_phut,gap_max_phut,gap_mean_phut"
    ]
    assert (tmp_path / "cham-fallback.txt").read_bytes() == b""


def test_run_when_cham_csv_exists_keeps_the_bytes_and_returns_two(tmp_path, monkeypatch, capsys):
    keep = "bien_so,thoi_gian,anh,ghi_chu\r\n43A-94619,17:41,43A-94619/keep.jpg,\r\n".encode()
    (tmp_path / "cham.csv").write_bytes(keep)
    calls = []
    _spy(monkeypatch, calls)

    assert cham.run(tmp_path) == 2

    assert (tmp_path / "cham.csv").read_bytes() == keep
    assert calls == []
    assert "da_co" in capsys.readouterr().out


def test_cham_source_uses_no_quantity_core_and_no_workbook_reader():
    text = Path(cham.__file__).read_text(encoding="utf-8")
    assert "kcs_core" not in text
    assert "openpyxl" not in text


def test_recognize_pngs_empty_does_not_import_rapidocr(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def blocked(name, *args, **kwargs):
        if name == "rapidocr" or name.startswith("rapidocr."):
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)
    assert cham.recognize_pngs([]) == {}


def _fake_rapidocr(monkeypatch, tmp_path, calls, raise_on_cuda=False):
    """A fake rapidocr package whose RapidOCR records params and reads one time."""
    package = tmp_path / "fakepkg"
    (package / "models").mkdir(parents=True, exist_ok=True)
    (package / "__init__.py").write_text("", encoding="utf-8")

    class FakeResult:
        txts = ("07:01",)

    class FakeRapidOCR:
        def __init__(self, params=None):
            calls.append(params or {})
            if raise_on_cuda and (params or {}).get("EngineConfig.onnxruntime.use_cuda"):
                raise RuntimeError("no cuda")

        def __call__(self, path):
            return FakeResult()

    module = types.ModuleType("rapidocr")
    module.__file__ = str(package / "__init__.py")
    module.RapidOCR = FakeRapidOCR
    monkeypatch.setitem(sys.modules, "rapidocr", module)


def test_recognize_pngs_uses_cpu_and_says_so_when_cuda_is_absent(
    monkeypatch, tmp_path, capsys
):
    import onnxruntime

    calls = []
    _fake_rapidocr(monkeypatch, tmp_path, calls)
    monkeypatch.setattr(
        onnxruntime, "get_available_providers", lambda: ["CPUExecutionProvider"]
    )
    png = tmp_path / "one.png"
    png.write_bytes(b"")

    got = cham.recognize_pngs([png])

    assert calls[0]["EngineConfig.onnxruntime.use_cuda"] is False
    assert "RapidOCR CPUExecutionProvider (CUDAExecutionProvider absent)" in (
        capsys.readouterr().err
    )
    assert got[png] == "07:01"


def test_recognize_pngs_rebuilds_on_cpu_when_cuda_init_fails(
    monkeypatch, tmp_path, capsys
):
    import onnxruntime

    calls = []
    _fake_rapidocr(monkeypatch, tmp_path, calls, raise_on_cuda=True)
    monkeypatch.setattr(
        onnxruntime,
        "get_available_providers",
        lambda: ["CUDAExecutionProvider", "CPUExecutionProvider"],
    )
    png = tmp_path / "one.png"
    png.write_bytes(b"")

    got = cham.recognize_pngs([png])

    assert len(calls) == 2
    assert calls[0]["EngineConfig.onnxruntime.use_cuda"] is True
    assert calls[1]["EngineConfig.onnxruntime.use_cuda"] is False
    assert "RapidOCR CPUExecutionProvider (CUDA init failed)" in capsys.readouterr().err
    assert got[png] == "07:01"


# --- the two pixmap masks against synthetic samples -------------------------


class _StubPix:
    def __init__(self, width, height, samples):
        self.w, self.h, self.n, self.samples = width, height, 3, samples


class _StubDoc:
    """A pymupdf document stub: a real page rect, a synthetic pixmap."""

    def __init__(self, pix):
        self._pix = pix
        self.rect = cham.pymupdf.Rect(0, 0, 80, 160)

    def __getitem__(self, index):
        return self

    def get_pixmap(self, matrix=None, clip=None, alpha=False):
        return self._pix

    def close(self):
        return None


def _buffer(width, height, background, pixels):
    buf = bytearray(bytes(background) * (width * height))
    for (y, x), rgb in pixels.items():
        i = (y * width + x) * 3
        buf[i : i + 3] = bytes(rgb)
    return bytes(buf)


def _oracle_clock(samples, width, height, channels):
    """The pre-NumPy per-pixel _clock_pixmap, calling the _core predicate."""
    counts = []
    for y in range(height):
        base = y * width * channels
        hit = 0
        for x in range(width):
            i = base + x * channels
            if cham._core(samples[i], samples[i + 1], samples[i + 2]):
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
            if cham._core(samples[i], samples[i + 1], samples[i + 2]):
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
            if cham._core(samples[i], samples[i + 1], samples[i + 2]):
                j = ((yy + pad) * own + (x + pad)) * 3
                dst[j] = dst[j + 1] = dst[j + 2] = 0
                black += 1
    if black * 5 > cw * ch:
        return None
    return bytes(dst)


def test_clock_pixmap_matches_the_core_predicate_oracle(monkeypatch):
    width, height, channels = 80, 40, 3
    pixels = {}
    for y in range(8, 30):
        for x in (10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50, 70):
            pixels[(y, x)] = (250, 255, 248)
    # A one-off threshold miss on the top clock row: each fails exactly one leg.
    pixels[(8, 2)] = (255, 255, 220)
    pixels[(8, 3)] = (255, 230, 250)
    pixels[(8, 4)] = (200, 255, 255)
    pixels[(8, 71)] = (247, 255, 230)
    samples = _buffer(width, height, (0, 0, 0), pixels)
    monkeypatch.setattr(cham.pymupdf, "open", lambda path: _StubDoc(
        _StubPix(width, height, samples)
    ))

    got = cham._clock_pixmap(Path("stub.jpg"))

    assert got is not None
    assert bytes(got.samples) == _oracle_clock(samples, width, height, channels)
