"""kcs cham pure rules — no photo fixture, no OCR engine, no host needed."""

import sys
import types
from pathlib import Path

import numpy as np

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
    def fake(crops, groups=None, how="join"):
        calls.append(list(crops))
        return []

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
    assert cham.recognize_pngs([]) == []


def test_recognize_pngs_refuses_a_str_or_path_before_the_engine():
    for crop in ("one.png", Path("one.png")):
        try:
            cham.recognize_pngs([crop])
        except cham.OcrError:
            continue
        raise AssertionError(f"{crop!r} did not raise OcrError")


def _fake_rapidocr(
    monkeypatch,
    tmp_path,
    calls,
    raise_on_cuda=False,
    texts=("07:01",),
    rec=None,
    cls=None,
    det=None,
    crop=None,
    rec_texts=None,
    session_providers=("CPUExecutionProvider",),
):
    """A fake rapidocr package whose RapidOCR records params, cls, det, and rec."""
    package = tmp_path / "fakepkg"
    (package / "models").mkdir(parents=True, exist_ok=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    seen = [] if rec is None else rec
    cls_seen = [] if cls is None else cls
    rec_queue = list(rec_texts) if rec_texts is not None else None
    providers_by_stage = (
        session_providers
        if isinstance(session_providers, dict)
        else {name: session_providers for name in ("det", "cls", "rec")}
    )

    class FakeResult:
        def __init__(self, txts):
            self.txts = txts

    class FakeCls:
        def __init__(self, img_list):
            self.img_list = img_list

    class FakeDet:
        def __init__(self):
            self.boxes = np.zeros((1, 4), dtype=np.float32)

    class TextRecInput:
        def __init__(self, img=None, return_word_box=False):
            self.img = img
            self.return_word_box = return_word_box

    class FakeSession:
        def __init__(self, name):
            self.providers = providers_by_stage[name]

        def get_providers(self):
            return list(self.providers)

    class FakeComponent:
        def __init__(self, callback, name):
            self._callback = callback
            self.session = types.SimpleNamespace(session=FakeSession(name))

        def __call__(self, *args, **kwargs):
            return self._callback(*args, **kwargs)

    class FakeRapidOCR:
        def __init__(self, params=None):
            calls.append(params or {})
            if raise_on_cuda and (params or {}).get("EngineConfig.onnxruntime.use_cuda"):
                raise RuntimeError("no cuda")
            self.text_cls = FakeComponent(self._text_cls, "cls")
            self.text_det = FakeComponent(self._text_det, "det")
            self.text_rec = FakeComponent(self._text_rec, "rec")

        def __call__(self, img):
            # The assertion that the engine object is never called: reaching here fails.
            raise AssertionError("the engine object must not be called")

        def _text_cls(self, img_list):
            cls_seen.append(list(img_list))
            return FakeCls(list(img_list))

        def _text_det(self, img):
            if det is None:
                raise AssertionError("text_det must not run on the fast path")
            det.append(img)
            return FakeDet()

        def _text_rec(self, args):
            seen.append(args)
            batch = list(args.img)
            if rec_queue is not None:
                txts = tuple(rec_queue.pop(0))
            else:
                txts = tuple(texts)
                if len(txts) == 1:
                    txts = txts * len(batch)
            return FakeResult(txts)

    if crop is not None:

        def crop_text_regions(self, img, boxes):
            crop.append(img)
            return [np.full((4, 4, 3), 200, dtype=np.uint8)]

        FakeRapidOCR.crop_text_regions = crop_text_regions

    module = types.ModuleType("rapidocr")
    module.__file__ = str(package / "__init__.py")
    module.RapidOCR = FakeRapidOCR
    monkeypatch.setitem(sys.modules, "rapidocr", module)
    rec_module = types.ModuleType("rapidocr.ch_ppocr_rec")
    rec_module.TextRecInput = TextRecInput
    monkeypatch.setitem(sys.modules, "rapidocr.ch_ppocr_rec", rec_module)


def test_recognize_pngs_uses_cpu_and_says_so_when_cuda_is_absent(
    monkeypatch, tmp_path, capsys
):
    import onnxruntime

    calls = []
    _fake_rapidocr(monkeypatch, tmp_path, calls)
    monkeypatch.setattr(
        onnxruntime, "get_available_providers", lambda: ["CPUExecutionProvider"]
    )
    img = np.zeros((8, 8, 3), dtype=np.uint8)

    got = cham.recognize_pngs([img])

    assert calls[0]["EngineConfig.onnxruntime.use_cuda"] is False
    assert "RapidOCR CPUExecutionProvider (CUDAExecutionProvider absent)" in (
        capsys.readouterr().err
    )
    assert got == ["07:01"]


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
    img = np.zeros((8, 8, 3), dtype=np.uint8)

    got = cham.recognize_pngs([img])

    assert len(calls) == 2
    assert calls[0]["EngineConfig.onnxruntime.use_cuda"] is True
    assert calls[1]["EngineConfig.onnxruntime.use_cuda"] is False
    assert "RapidOCR CPUExecutionProvider (CUDA init failed)" in capsys.readouterr().err
    assert got == ["07:01"]


def test_recognize_pngs_reports_cpu_when_cuda_is_listed_but_sessions_fall_back(monkeypatch, tmp_path, capsys):
    import onnxruntime

    calls = []
    _fake_rapidocr(monkeypatch, tmp_path, calls)
    monkeypatch.setattr(
        onnxruntime,
        "get_available_providers",
        lambda: ["CUDAExecutionProvider", "CPUExecutionProvider"],
    )
    img = np.zeros((8, 8, 3), dtype=np.uint8)

    got = cham.recognize_pngs([img])

    stderr = capsys.readouterr().err
    assert (
        "RapidOCR CPUExecutionProvider "
        "(CUDAExecutionProvider listed but session uses CPU)"
    ) in stderr
    assert "RapidOCR CUDAExecutionProvider" not in stderr
    assert got == ["07:01"]


def test_recognize_pngs_reports_cuda_when_every_session_uses_cuda(monkeypatch, tmp_path, capsys):
    import onnxruntime

    calls = []
    _fake_rapidocr(
        monkeypatch,
        tmp_path,
        calls,
        session_providers=("CUDAExecutionProvider", "CPUExecutionProvider"),
    )
    monkeypatch.setattr(
        onnxruntime,
        "get_available_providers",
        lambda: ["CUDAExecutionProvider", "CPUExecutionProvider"],
    )

    cham.recognize_pngs([np.zeros((8, 8, 3), dtype=np.uint8)])

    assert capsys.readouterr().err == "RapidOCR CUDAExecutionProvider\n"


def test_recognize_pngs_reports_each_provider_when_sessions_are_mixed(monkeypatch, tmp_path, capsys):
    import onnxruntime

    calls = []
    _fake_rapidocr(
        monkeypatch,
        tmp_path,
        calls,
        session_providers={
            "det": ("CUDAExecutionProvider", "CPUExecutionProvider"),
            "cls": ("CPUExecutionProvider",),
            "rec": ("CUDAExecutionProvider", "CPUExecutionProvider"),
        },
    )
    monkeypatch.setattr(
        onnxruntime,
        "get_available_providers",
        lambda: ["CUDAExecutionProvider", "CPUExecutionProvider"],
    )

    cham.recognize_pngs([np.zeros((8, 8, 3), dtype=np.uint8)])

    assert capsys.readouterr().err == (
        "RapidOCR mixed providers: det=CUDAExecutionProvider, "
        "cls=CPUExecutionProvider, rec=CUDAExecutionProvider\n"
    )


def test_recognize_pngs_batches_once_and_keeps_order(monkeypatch, tmp_path):
    import onnxruntime

    calls, rec = [], []
    _fake_rapidocr(monkeypatch, tmp_path, calls, texts=("aa", "bb"), rec=rec)
    monkeypatch.setattr(
        onnxruntime, "get_available_providers", lambda: ["CPUExecutionProvider"]
    )
    first = np.zeros((8, 8, 3), dtype=np.uint8)
    second = np.full((10, 6, 3), 9, dtype=np.uint8)

    got = cham.recognize_pngs([first, second])

    assert len(rec) == 1
    assert rec[0].return_word_box is False
    assert len(rec[0].img) == 2
    assert all(isinstance(img, np.ndarray) for img in rec[0].img)
    assert calls[0]["Rec.rec_batch_num"] == 16
    assert got == ["aa", "bb"]


def test_recognize_pngs_detects_only_the_group_without_one_time(
    monkeypatch, tmp_path
):
    import onnxruntime

    calls, rec, cls, det, crop = [], [], [], [], []
    _fake_rapidocr(
        monkeypatch,
        tmp_path,
        calls,
        rec=rec,
        cls=cls,
        det=det,
        crop=crop,
        rec_texts=[("07:01", "07:01", "nope"), ("18:05",)],
    )
    monkeypatch.setattr(
        onnxruntime, "get_available_providers", lambda: ["CPUExecutionProvider"]
    )
    first = np.zeros((8, 8, 3), dtype=np.uint8)
    second = np.full((10, 6, 3), 9, dtype=np.uint8)
    third = np.full((12, 12, 3), 5, dtype=np.uint8)

    got = cham.recognize_pngs([first, second, third], groups=[2, 1], how="join")

    assert len(cls) == 1 and len(cls[0]) == 3
    assert len(rec) == 2
    assert len(rec[0].img) == 3
    assert len(det) == 1 and det[0] is third
    assert len(crop) == 1 and crop[0] is third
    assert len(rec[1].img) == 1
    assert rec[1].img[0] is not first
    assert rec[1].img[0] is not second
    assert rec[1].img[0] is not third
    assert int(rec[1].img[0][0, 0, 0]) == 200
    assert got[0] == "07:01"
    assert got[1] == "07:01"
    assert cham._one_time(got[2]) == "18:05"


def test_run_skips_det_when_the_clock_or_a_band_batch_already_solved(
    tmp_path, monkeypatch
):
    # A solved clock: the photo never reaches recognize_pngs.
    solved_dir = tmp_path / "solved"
    solved_dir.mkdir()
    photo = solved_dir / "43A-94619_1.jpg"
    monkeypatch.setattr(cham, "_day_photos", lambda day: [("43A-94619", photo)])
    monkeypatch.setattr(cham, "_templates", lambda photos: {})
    monkeypatch.setattr(cham, "_read_clock", lambda jpg, templates: "07:01")
    seen = []
    monkeypatch.setattr(
        cham,
        "recognize_pngs",
        lambda crops, groups=None, how="join": seen.append((crops, groups, how)) or [],
    )

    assert cham.run(solved_dir) == 0

    assert seen == []

    # A solved band batch: one recognize call, then raw and recover add nothing.
    band_dir = tmp_path / "band"
    band_dir.mkdir()
    photo2 = band_dir / "43A-94619_1.jpg"
    monkeypatch.setattr(cham, "_day_photos", lambda day: [("43A-94619", photo2)])
    monkeypatch.setattr(cham, "_read_clock", lambda jpg, templates: "")
    band_a = np.zeros((8, 8, 3), dtype=np.uint8)
    band_b = np.full((8, 8, 3), 3, dtype=np.uint8)
    monkeypatch.setattr(cham, "_band_crops", lambda jpg: [band_a, band_b])
    monkeypatch.setattr(
        cham, "_raw_crop", lambda jpg: (_ for _ in ()).throw(AssertionError("raw"))
    )

    # The plan's raising _recover stub cannot fire because run always calls it;
    # this stub raises only if that call still has a photo to recover (a deviation).
    def no_pending(rows):
        assert not [row for row in rows if not row["skip"] and not row["time"]]

    monkeypatch.setattr(cham, "_recover", no_pending)
    recorded = []
    monkeypatch.setattr(
        cham,
        "recognize_pngs",
        lambda crops, groups=None, how="join": (
            recorded.append((list(crops), groups, how)) or ["07:01", "07:01"]
        ),
    )

    assert cham.run(band_dir) == 0

    assert len(recorded) == 1
    crops, groups, how = recorded[0]
    assert len(crops) == 2 and crops[0] is band_a and crops[1] is band_b
    assert groups == [2]
    assert how == "join"


def test_recover_passes_each_group_as_one_photo(monkeypatch):
    row = {
        "plate": "43A-94619",
        "name": "x.jpg",
        "path": Path("must-not-open.jpg"),
        "time": "",
        "note": "",
        "bien_lech": False,
        "skip": False,
    }
    monkeypatch.setattr(cham, "_clip", lambda *a, **k: None)
    monkeypatch.setattr(
        cham, "_render", lambda pix, height, pad=28: np.zeros((4, 4, 3), np.uint8)
    )
    monkeypatch.setattr(cham, "_mask_pixmap", lambda path: types.SimpleNamespace(h=8))
    monkeypatch.setattr(cham, "_clock_pixmap", lambda path: None)
    monkeypatch.setattr(cham, "_date_ink", lambda pix: pix)
    calls = []

    def fake(crops, groups=None, how="join"):
        calls.append((list(crops), groups, how))
        return ["nope"] * len(crops)

    monkeypatch.setattr(cham, "recognize_pngs", fake)

    cham._recover([row])

    crops, groups, how = calls[0]
    assert how == "each"
    assert groups == [len(crops)]
    assert row["time"] == ""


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


def _oracle_mask(samples, width, height, channels):
    """The pre-NumPy per-pixel _mask_pixmap, calling the four predicates."""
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
            r, g, b = samples[i], samples[i + 1], samples[i + 2]
            if cham._orange(r, g, b):
                orange_xs.append(x)
            if cham._card(r, g, b):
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
            r, g, b = samples[i], samples[i + 1], samples[i + 2]
            if cham._card(r, g, b) or cham._orange(r, g, b) or cham._ink(r, g, b):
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
                if cham._ink(samples[i], samples[i + 1], samples[i + 2]):
                    k = (y * width + x) * 3
                    dst[k] = dst[k + 1] = dst[k + 2] = 0
        x = 0
        while x < width:
            i = base + x * channels
            if not cham._white(samples[i], samples[i + 1], samples[i + 2]):
                x += 1
                continue
            x2 = x + 1
            while x2 < width:
                j = base + x2 * channels
                if cham._white(samples[j], samples[j + 1], samples[j + 2]):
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
    return bytes(dst)


def test_pixmap_masks_match_the_predicate_oracles(monkeypatch):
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

    # The stamp mask: 1200x40 with signal on row 20 only.
    width, height, channels = 1200, 40, 3
    pixels = {
        (20, 4): (255, 180, 120),  # b=120 misses the orange leg by one
        (20, 6): (50, 50, 80),  # ink left of the first orange column
        (20, 40): (89, 89, 119),  # r+g+b=297 would wrap in uint8
        (20, 50): (50, 50, 80),
        (20, 60): (240, 250, 245),  # a 1-px white run inside the window
        (20, 1111): (255, 230, 220),
    }
    for x in range(10, 35):
        pixels[(20, x)] = (255, 180, 40)  # exactly 25 orange columns
    for x in range(100, 190):
        pixels[(20, x)] = (255, 221, 211)  # the 90-px card run
    for x in range(900, 1051):
        pixels[(20, x)] = (240, 250, 245)  # a 151-px white run stays white
    for x in range(1100, 1110):
        pixels[(20, x)] = (240, 250, 245)  # a 10-px white run outside: painted
    samples = _buffer(width, height, (0, 128, 0), pixels)
    monkeypatch.setattr(
        cham.pymupdf, "open", lambda path: _StubDoc(_StubPix(width, height, samples))
    )

    got = cham._mask_pixmap(Path("stub.jpg"))

    assert got is not None
    assert bytes(got.samples) == _oracle_mask(samples, width, height, channels)


def test_bgr_helper_reverses_channels_into_an_owned_array():
    got = cham._bgr(_StubPix(2, 1, bytes([1, 2, 3, 4, 5, 6])))

    assert got.flags["C_CONTIGUOUS"]
    assert got.tolist() == [[[3, 2, 1], [6, 5, 4]]]
