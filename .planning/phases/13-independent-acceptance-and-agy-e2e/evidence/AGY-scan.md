# AGY scan E2E — second run or named gap

**Plan:** 13-07 Task 3 (phase 13-independent-acceptance-and-agy-e2e)
**Recorded:** 2026-09-20
**Gate:** blocking-human
**Requirements:** AGY-02, RUN-02
**Decisions executed:** D-06, D-07, D-08, D-14, D-15

## Verdict

**Gap token: `no_independent_scan`.**

D-01 was answered `none` (`evidence/D-01-sources.md`): the engineer designated no real
clear scan. No second run was started, so no scan run id exists, no scan screenshots
exist and no scan parity table exists. No raster twin and no PNG render was substituted
(D-06). This file does not reuse the vector case's results and the vector pack was left
untouched.

`ocr_not_ready` is **not** the gap token: OCR was probed live and is ready (section 2).
The missing input is the document, not the engine.

---

## 1. Which of the two gap branches applies

Task 3 defines three tokens: `ocr_not_ready`, `no_independent_scan`, `host_failed`.
In the order the task's instructions require:

1. `kcs ocr --status` was run **first** — OCR is ready, so `ocr_not_ready` does **not**
   apply.
2. D-01 named no scan — so `no_independent_scan` **applies** and the scan case stops
   here exactly as the task specifies ("do not stall or rewrite the vector pack").
3. `host_failed` does not apply: no host or Excel step was attempted, so nothing
   failed. There is no failed run to save and no D-14 error/impact/fix/retest to write
   for a step that never ran.

---

## 2. `ocr_status` — run live, vie+eng ready

Command actually run:

```
PYTHONUTF8=1 uv run kcs ocr --status
```

Recorded envelope (`status: ok`):

| Key | Value |
|-----|-------|
| `engine` | `pymupdf-bundled-tesseract` |
| `pymupdf_version` | `1.28.2` |
| `tessdata_dir` | `C:\Users\ngleh\AppData\Local\kcs-tool\tessdata` |
| `languages.vie` | `true` |
| `languages.eng` | `true` |
| `missing` | `[]` |
| `next_action` | `null` |
| `smoke.ran` / `smoke.ok` | `true` / `true` |

So the scan **engine and both traineddata packs are present and passing their smoke
test**. The scan case is blocked by the absence of a document, not by the OCR runtime.
This also confirms the Phase 10 setup is still live on this machine — the roadmap note
"OCR chưa cài" stays stale, exactly as the 2026-09-19 research recorded.

---

## 3. What a real scan would have to be, and what is on disk

The scan case requires a **real clear scan** of a box-culvert source. Enumerated on
this machine:

| File | Type | Usable as the scan case? |
|------|------|--------------------------|
| `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` | vector PDF | **No** — KM122 is the recorded development set (`DEV-SET.md`); a vector PDF is not a scan |
| `templates/moi-noi/BG 566 - Thanh D25, ống D42, TCS, BCN 25.6.26.pdf` | vector PDF | **No** — not a culvert BOQ scan |
| `templates/coc_tre_km119/Don_dat_hang_coc_tre_dot_1.pdf` | vector PDF | **No** — a purchase order, not a BOQ scan |
| `templates/13 Nghiem thu dot 13 Km30+087-Km32+000/03 Khoi luong - Gia tri/Gia tri thanh toan HN-CL (HLHT-564) ÐT 13 (27_12_2025) PLHÐ 02_xlsx.pdf` | vector PDF | **No** — a payment summary PDF |
| `templates/coc_tre_km119/đơn đặt hàng.jpg` (417,252 B) | raster JPEG | **No** — the single raster on disk is a purchase order, not a clear culvert BOQ scan |

Four vector PDFs and **one** raster image exist. The raster is not a box-culvert BOQ
and `HOLD-OUT-PLAN.md` records that nothing is locked as hold-out. `runs/` and `out/`
hold **82 PNG files**, all of them tool-rendered previews, thumbnails, overlays or
plot renders — a PNG render is explicitly **not** the scan case (D-06), so none was
promoted to one.

**Named gap `no_independent_scan`.** Missing input: a real clear scan of a box-culvert
source. Unblock: designate one at a D-01 checkpoint (the engineer has the only
authority to name it), then run this task's second case — propose → reject/edit →
approve → takeoff → Excel/PDF + audit — in AGY with its own run id, its own evidence
folder and its own CLI parity table (D-06, D-08).

---

## 4. Scan run id, screenshots and parity

| Item | Value |
|------|-------|
| Scan run id | **none minted** — `no_independent_scan` |
| `evidence/screenshots/scan/` | exists, holds `.gitkeep` only — **no image created or reconstructed** |
| Scan CLI parity table | **none** — no run, so no `cli_steps.json` / `mcp_steps.json` pair |
| Scan host log | **none** — no AGY session was driven |

Missing scan screenshots are **named here, not reconstructed** (D-07). No tool-preview
PNG was relabelled as a host capture.

---

## 5. The vector pack was not touched

`evidence/AGY-vector.md`, `evidence/AGY-mcp-cache.md` and
`evidence/AGY-host-log-5d380689.json` are unchanged by this task. A passing vector case
does **not** cover the scan case (D-06), and this file deliberately contains no vector
result, no vector run id and no vector number.

---

## 6. Refreshed D-10 cells

The plan asks that the D-10 AGY-02 and RUN-02 cells be refreshed from both packs.
Neither cell moves to an evidenced label, because neither pack produced host evidence
beyond a host-log extract of a Phase 08 session.

| D-10 cell | Refreshed value | Evidence / blocker |
|-----------|-----------------|--------------------|
| **AGY-02** | `pending_host_evidence` | the live vector walk, its screenshots S1–S5 and its parity table are named gaps (`AGY-vector.md` §1, §3, §4); the scan case is `no_independent_scan` (this file). Only a real host-log extract exists. Not closed from unit tests, and not closed from an in-process MCP client |
| **RUN-02** | `pending_host_evidence` | the run-level step-by-step parity table was not produced for either case; the per-op parity machinery proven in 13-04/13-05 is not a substitute for a case-level table (D-08) |
| EVAL-03 | `not_measured` | no culvert run, no closed reference, CARRY-04 unresolved (`AGY-vector.md` §6) |

The closed D-10 label set is respected: `pending_host_evidence` is the honest label
when the host evidence is missing, exactly as the plan's must_haves state.

---

## 7. What this file does NOT claim

- It does not claim a scan case ran on a real clear scan. It did not.
- It does not claim OCR is the blocker. OCR is ready and was probed live.
- It does not reuse any vector result as scan coverage.
- It does not substitute a raster twin or a PNG render, and it does not relabel one.
- It does not claim AGY-02 or RUN-02 is evidenced.
