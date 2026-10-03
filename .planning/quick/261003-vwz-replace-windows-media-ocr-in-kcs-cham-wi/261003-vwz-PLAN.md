---
phase: 261003-vwz
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - pyproject.toml
  - uv.lock
  - src/kcs_cli/cham.py
  - tests/test_cham.py
autonomous: true
requirements: []
estimate:
  tokens: 25000
  raw_tokens: 25000
  tasks: 1
  confidence: low
must_haves:
  truths:
    - "recognize_pngs([]) returns {} and does not import rapidocr."
    - "A non-empty call builds one RapidOCR engine, points it at the three ONNX files inside the installed rapidocr package, and reuses that engine for every path."
    - "Each path maps to the recognition lines joined with ' | '. Engine or import failure raises the existing OcrError. An empty read is an empty string, not an exception."
    - "cham.csv columns, time parsing, crops, Excel, and PDF are unchanged. Tests that monkeypatch recognize_pngs still pass without a live engine."
    - "No weight download and no image or OCR text leaves the machine."
  artifacts:
    - path: src/kcs_cli/cham.py
      provides: "recognize_pngs on local RapidOCR"
      contains: "RapidOCR"
    - path: pyproject.toml
      provides: "pinned rapidocr and onnxruntime"
      contains: "rapidocr>=3.9.2,<3.10"
    - path: uv.lock
      provides: "lock for those two direct dependencies"
      contains: "rapidocr"
    - path: tests/test_cham.py
      provides: "empty-batch test that blocks the rapidocr import"
      contains: "recognize_pngs"
  key_links:
    - from: src/kcs_cli/cham.py recognize_pngs
      to: rapidocr.RapidOCR
      via: "one engine, params Det/Rec/Cls.model_path set to the three files under the package models directory"
      pattern: "Det.model_path"
    - from: src/kcs_cli/cham.py run and _recover
      to: recognize_pngs
      via: "unchanged callers; Path keys; ' | ' joined text still feeds _one_time and _unique_times"
      pattern: "recognize_pngs"
---

<objective>
Replace the in-process Windows OCR shell batch in `kcs cham` with one local RapidOCR engine. Same `recognize_pngs(paths) -> dict` contract. Same cham.csv columns.

Purpose: recognition stays on this machine. The inspected PyPI wheel already contains the weights, so runtime must not fetch them.
Output: pyproject.toml, uv.lock, the new `recognize_pngs`, one empty-batch test.

Source audit: no ROADMAP goal, no REQ id, no RESEARCH.md, no CONTEXT.md D-id. The locked decision in the planning prompt is the only source. This plan covers it. `docs/cham-chuyen.md` is out of scope (the "Không cài OCR" sentence stays). No API, no identity model, no schema.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@src/kcs_cli/cham.py
@tests/test_cham.py
@pyproject.toml
</context>

<tasks>

<task type="tracer">
  <name>Swap cham OCR to local RapidOCR</name>
  <files>pyproject.toml, uv.lock, src/kcs_cli/cham.py, tests/test_cham.py</files>
  <read_first>
    Read src/kcs_cli/cham.py from the OcrError class through the end of recognize_pngs (the shell batch and its script constant). Read the import block. Read tests/test_cham.py through the monkeypatch helper. Read pyproject.toml dependencies. Do not open a photo. Do not edit docs/cham-chuyen.md. Do not edit Excel or PDF code.
  </read_first>
  <action>
    Package, confirmed on PyPI 2026-10-03. Add these two direct dependencies to pyproject.toml and no others. rapidocr 3.9.2 is a py3-none-any wheel, requires-python >=3.8,<4. Its wheel contains rapidocr/models/PP-OCRv6_det_small.onnx, PP-OCRv6_rec_small.onnx, and ch_ppocr_mobile_v2.0_cls_mobile.onnx. Import is `from rapidocr import RapidOCR`. The older rapidocr-onnxruntime 1.4.4 line requires-python <3.13, so it does not cover this project's >=3.10,<3.14 range; do not add it. rapidocr does not depend on onnxruntime, but its default engine imports onnxruntime. onnxruntime 1.23.2 is the last release with win_amd64 wheels for cp310 through cp313; 1.24 drops cp310. Do not add paddlepaddle. Do not add opencv, requests, or a second OCR library; rapidocr already pulls opencv_python.

    Dependency strings, exact:
    rapidocr>=3.9.2,<3.10
    onnxruntime>=1.21.1,<1.24

    From the repo root run `uv lock` so uv.lock records them. Do not hand-edit the lock. If resolution fails, stop. Do not widen the caps.

    In src/kcs_cli/cham.py delete the script constant above recognize_pngs, the banner comment on that section, and the batch-size constant that only the shell loop used. Delete `import subprocess` only if nothing else in the file still uses it. Keep tempfile, shutil, and sys; run() still uses them. Keep class OcrError unchanged.

    Replace recognize_pngs. Lazy import stays inside the function, after the empty check, so `import kcs_cli.cham` and the monkeypatched tests work even if rapidocr is not installed. Body, in order:
    Build wanted as Path objects from paths. If wanted is empty, return {} and do not import rapidocr and do not construct an engine.
    Otherwise import rapidocr and RapidOCR from rapidocr. On ImportError raise OcrError(str(exc)) from exc.
    models = Path(rapidocr.__file__).resolve().parent / "models".
    Construct one RapidOCR with params Det.model_path, Rec.model_path, and Cls.model_path set to the str() of models / PP-OCRv6_det_small.onnx, models / PP-OCRv6_rec_small.onnx, and models / ch_ppocr_mobile_v2.0_cls_mobile.onnx. Passing model_path skips the library download branch. Do not leave those three null. Do not call rapidocr.download_models. Do not set Rec.rec_keys_path. Do not change engine_type (the bundled rec file has a character metadata key, so the recognizer does not fetch a dict).
    Any exception from that constructor raises OcrError(str(exc)) from exc.
    Reuse that one engine for every path in wanted. Call engine with the local filesystem string of the path. Never pass an http or https URL (the loader GETs those).
    For each result, txts is () when the result is None or has no txts. Otherwise use result.txts. Store found[path] = " | ".join(txts) using the Path from wanted, not a new string key. That is the same separator the old line join used, so _one_time and _unique_times still see HH:MM.
    An exception from a call raises OcrError(str(exc)) from exc. A result with no text is an empty string, not an error.
    Return found. Do not crop, do not change time-parse helpers, do not change callers in run or _recover.

    Append one test to tests/test_cham.py. Monkeypatch builtins.__import__ so a name equal to rapidocr, or starting with rapidocr., raises ImportError. Call cham.recognize_pngs([]) and assert {}. Do not add a test that constructs RapidOCR, opens an image, or downloads a model. Do not change the existing monkeypatch helper.
  </action>
  <verify>
    <automated>uv run pytest tests/test_cham.py -q</automated>
  </verify>
  <done>
    pyproject.toml lists rapidocr>=3.9.2,<3.10 and onnxruntime>=1.21.1,<1.24. uv.lock is updated by uv lock. recognize_pngs([]) is {} and does not import rapidocr. The shell batch and its script constant are gone from src/kcs_cli/cham.py. Non-empty recognition uses one RapidOCR pointed at the three packaged ONNX files, joins lines with " | ", and raises OcrError on failure. uv run pytest tests/test_cham.py -q passes from the repo root. docs/cham-chuyen.md is untouched.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| local PNG/JPG → RapidOCR | Untrusted image bytes become text. Text is data for the existing time regex, never a command and never a URL. |
| process → network | rapidocr vendors requests and a modelscope download helper. That helper must not run. |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261003-01 | Information disclosure | recognize_pngs / RapidOCR DownloadFile | high | mitigate | Pass the three packaged ONNX paths as Det.model_path, Rec.model_path, and Cls.model_path so the null-path download branch does not run. Do not call download_models. Pass local paths, never http(s) URLs. Empty input returns before the import. |
| T-261003-02 | Tampering | OCR text stored in the row note | medium | mitigate | Keep the text inside the existing string join and the existing time regex. Do not eval it, do not pass it to a shell, do not change _one_time or _unique_times. |
| T-261003-SC | Tampering | uv add of rapidocr and onnxruntime | high | mitigate | Only the two pinned direct deps above. Both confirmed on pypi.org: rapidocr 3.9.2 wheel (models inside, no install script) and onnxruntime 1.21–1.23 win_amd64 wheels for cp310–cp313. No paddlepaddle, no rapidocr-onnxruntime, no extra OCR package. |
</threat_model>

<verification>
From the repo root: `uv run pytest tests/test_cham.py -q`.
Also confirm src/kcs_cli/cham.py has no powershell.exe and no Windows.Media reference, and that pyproject.toml contains the two dependency strings.
</verification>

<success_criteria>
recognize_pngs still returns path → text. Empty input returns {} without loading RapidOCR. A real batch would use one local ONNX engine and would not download weights. Existing cham unit tests pass without a live engine.
</success_criteria>

<output>
Create `.planning/quick/261003-vwz-replace-windows-media-ocr-in-kcs-cham-wi/261003-vwz-SUMMARY.md` when done
</output>
