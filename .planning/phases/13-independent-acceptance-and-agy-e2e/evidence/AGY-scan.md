# AGY scan E2E — second run or named gap

**Plan:** 13-16 Task 3 (phase 13-independent-acceptance-and-agy-e2e)
**Recorded:** 2026-09-21
**Gate:** blocking-human
**Requirements:** AGY-02, RUN-02
**Decisions executed:** D-06, D-07, D-08, D-14, D-15

## Verdict up front

**The independent real-scan second run was not driven in this session.**

this_session_scan: no_independent_scan

This is **this session's own observation**, not a copy of 13-11. The engineer was asked
the scan question again in its own blocking-human checkpoint and answered
`no_independent_scan`. No scan run id was minted, no PNG render was used, and nothing
was reconstructed to fill the case.

---

## 0. The engineer's resume signal, verbatim

The engineer's complete reply to this resume of the Task 3 checkpoint was:

```
done no_independent_scan
png: none
```

The decision token is `no_independent_scan` and the render line is `png: none`. Both are
recorded here as typed. `png: none` confirms that **no PNG render and no raster twin was
substituted** for the scan case (D-06). No scan run id was invented.

---

## 1. Selectors this plan reads

```
this_session_scan: no_independent_scan
this_resume_d01: none
png_render: none
```

`this_session_scan` is the selector the Task 3 `<verify>` reads. The other two lines are
this session's supporting facts.

**Standing fact — `this_resume_d01: none`** (13-14,
`evidence/D-01-sources.md`): the engineer designated **no** independent hold-out on the
third pass, and named **no real clear-scan document**. That is why there is no real
clear-scan to drive: the missing input is the document itself, not the tooling.

---

## 2. Prior-answer history (NOT this session's selector — nothing inherited)

- `prior_answer_history_scan:` 13-11 (2026-09-20) also answered
  `no_independent_scan` for the scan case. That is a history line under a **different
  key**, not this session's decision.

The two answers agree, but agreement is **not** inheritance. This plan asked the question
separately, in its own checkpoint, and recorded only the answer it actually received.
`this_session_scan` is deliberately this plan's own key so a stale
`no_independent_scan` left in an old file can never be read as this session's answer.

---

## 3. OCR was ready — so the token is NOT `ocr_not_ready`

`op_ocr_status` is **ready** in this session: engine `pymupdf-bundled-tesseract`,
`vie: true`, `eng: true`, `smoke.ok: true`. Both traineddata packs installed in Phase 10
(10-04) are present and pass the smoke check.

| Diagnostic | Result |
|------------|--------|
| Engine | `pymupdf-bundled-tesseract` |
| `vie` | ready (`true`) |
| `eng` | ready (`true`) |
| Smoke test | `ok: true` |

Because the OCR engine and language packs are ready, the gap token **cannot** be
`ocr_not_ready`. The blocker is the absent document, not the tooling — so the honest
token is `no_independent_scan`.

---

## 4. On-disk inventory — no real clear scan exists

The repository holds four vector PDFs and exactly one raster image
(`đơn đặt hàng.jpg`, a purchase order — not a clear box-culvert BOQ scan). No clear-scan
document is present that could serve as the second-run input.

Tool-rendered PNGs under `runs/` and `out/` are previews and overlays from the tool's own
rendering path. They are **not** a scan of a real document and do not qualify under D-06.
`png: none` records that none was used.

---

## 5. Scan artefacts and parity

| Item | Value |
|------|-------|
| Scan run id | none — gap token `no_independent_scan` |
| `evidence/screenshots/scan/` | holds `.gitkeep` only; nothing reconstructed |
| Scan CLI parity table | none |
| Scan host log | none |
| PNG render / raster twin | none (`png: none`) |

No scan run was driven, so `kcs eval --parity-table` was not run for a scan case and
`op_eval_parity` wrote no scan `parity.json`. RUN-02 stays unmeasured for the scan case
rather than fabricated.

---

## 6. Refreshed D-10 cells

| D-10 cell | Refreshed value | Evidence / blocker |
|-----------|-----------------|--------------------|
| **AGY-02** | `pending_host_evidence` | Vector walk is `no_vector_run` (Task 2) and the scan case is `no_independent_scan` (this file) — `host_log.json` existence alone is never `measured_pass` |
| **RUN-02** | `pending_host_evidence` | No case-level parity table was produced; `n_steps` cannot be read from an absent `parity.json` |
| **EVAL-03** | `not_measured` | No closed reference set (CARRY-04) |

---

## 7. What this file does NOT claim

- It does not claim OCR is the blocker — OCR is ready (`vie: true`, `eng: true`).
- It does not substitute a raster twin or a PNG render (`png: none`, D-06).
- It does not copy 13-11's `no_independent_scan` forward as if it were seen again; it is
  this session's own answer, and 13-11's sits under `prior_answer_history_scan`.
- It does not claim AGY-02 or RUN-02 is evidenced: both stay `pending_host_evidence`.
- It does not cite unit tests or an independent MCP stdio client as AGY-02 evidence.
- It does not treat vector absence as coverage for the scan case, nor the reverse — the
  two cases have separate files and separate selectors.
