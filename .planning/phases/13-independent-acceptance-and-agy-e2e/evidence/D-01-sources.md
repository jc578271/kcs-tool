# D-01 — Independent hold-out sources: the engineer's answer (resume)

**Plan:** 13-14 (phase 13-independent-acceptance-and-agy-e2e)
**Checkpoint:** Task 1 — resume D-01: name independent hold-out paths or confirm still none
**Gate:** blocking-human
**Recorded:** 2026-09-21
**Resume of:** 13-09 (which was itself a repeat of 13-06)

## The engineer's resume signal, verbatim

The engineer's complete reply to this resume of the D-01 checkpoint was:

```
done none
```

The decision token is `none`. It is recorded here as typed — it is not a list of
paths, not a "later", and not an approximation of one. No paraphrase of it is used
anywhere in this plan.

## Decision — the selector this plan reads

```
this_resume_d01: none
```

That line is the **only** selector this plan reads. The engineer designated **no**
independent hold-out sample on this third pass. No vector document and no real
clear-scan document was named. The tool therefore designates nothing:
`kcs eval --designate` is not run in this plan, and no catalogue records a hold-out
source. Tasks 2 and 3 parse exactly the key `this_resume_d01` and nothing else.

## Prior-answer history (NOT the selector — nothing is inherited)

- `prior_answer_history:` 13-06 (2026-09-20) answered `none`; 13-09 (2026-09-20)
  answered `none` again. Those are history lines, not this resume's decision.

The three answers agree, but agreement is **not** inheritance. Each plan asked the
question separately, in its own checkpoint, and recorded only the answer it actually
received. This plan does not copy 13-09's token into `this_resume_d01`; the engineer
answered this resume, and both the answer and the key are this resume's own
(`this_resume_d01` is deliberately a different key from any prior-answer key, so a
stale `none` left in an old file can never be mistaken for this resume's answer).

## No KM122 file was offered as hold-out

The engineer confirmed that no KM122 file is offered as a hold-out sample. This
matches the standing authority in `HOLD-OUT-PLAN.md`, which records that no
independent hold-out sample exists in this repository and that nothing is locked as
hold-out.

The KM122 set stays exactly what `DEV-SET.md` says it is:

- `templates/betong-cong-km122+000/01_BVTC_CONG 2X4X4-KM122+000 (25_08_2026).pdf` — role **development**: a development-only source per DEV-SET.md, never an independent scoring sample

Nothing from the KM122 set is designated, hashed into a scoring catalogue, answered
or scored anywhere in this plan. The three KM122 XLSX workbooks
(`02 Khoi luong Be tong CH KM122+000_Chuan.xlsx`, `02 Khoi luong CH KM122+000 (1).xlsx`,
`Don_dat_hang_KM122+000_1_sheet.xlsx`) are development sources too and are not
designated either. PNG renders and raster twins rendered from a PDF are never a
stand-in for a real scan, and no scan sample was named.

## Cross-check against the standing authority

| Source | What it says | Agrees with `none`? |
|--------|--------------|---------------------|
| `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/HOLD-OUT-PLAN.md` | No independent sample exists in this repository and nothing is locked as the independent set. | yes |
| `.planning/phases/09-vector-pdf-and-xlsx-evidence/eval/DEV-SET.md` | The KM122+000 sources are development-only, never golden and never independent; PNG renders are not scans. | yes |
| `.planning/phases/13-independent-acceptance-and-agy-e2e/13-CONTEXT.md` (D-01) | Chưa có mẫu thì giữ bước nghiệm thu chờ; mốc 2 vector + 2 scan thật là khuyến nghị chuẩn bị, không là cam kết giao mẫu. | yes |

The 2 vector + 2 real scan collection milestone is a recommendation for preparation,
not a delivery gate this plan had to satisfy. It is not met, and the `none` answer is
not a claim that it is.

## What this does NOT mean

- It does NOT close EVAL-01. EVAL-01 stays `accuracy_not_demonstrated`.
- It does NOT measure extractor quality: EVAL-02 stays `not_measured`.
- It does NOT lock anything, and it is not a signature on any sample.
- It does NOT make EVAL-01/EVAL-02 impossible — a later plan repeats this checkpoint
  the moment the engineer has independent samples to name.

## Consequence for the rest of plan 13-14

Task 2 starts a dedicated run, runs `kcs eval --catalog` and stops there: the
catalogue has no designated sources, so its status can only be
`accuracy_not_demonstrated`. Task 3 records EVAL-02 as `not_measured` and does not
lock an empty catalogue. Missing samples still block requirement closure — a waiting
label is the honest result, not a pass (D-01, D-10). `HOLD-OUT-PLAN.md` stays the
standing authority and is not edited.
